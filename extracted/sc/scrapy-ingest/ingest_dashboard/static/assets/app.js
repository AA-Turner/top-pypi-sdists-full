const $ = (id) => document.getElementById(id);
const view = $("view");
const connWrap = $("conn-wrap");
const connBtn = $("conn-btn");
const connPopover = $("conn-popover");
const connTitle = $("conn-title");
const connBody = $("conn-body");
const modal = $("modal");
const modalTitle = $("modal-title");
const modalBody = $("modal-body");
const modalCopy = $("modal-copy");
let modalCopyTimer = null;
const scrollTopBtn = $("scroll-top-btn");
const SCROLL_TOP_AT = 280;

const state = {
    jobsPage: 1,
    jobsFilter: {status: "", spider: ""},
    jobPage: {items: 1, requests: 1, logs: 1},
    requestFilter: "",
    requestIdFilter: null,
    logLevel: "",
    itemsSearch: "",
    logsSearch: "",
    modalRaw: "",
    jobsLoadError: null,
    expandedItemNests: new Set(),
    scrollLoading: false,
    scrollObserver: null,
    currentJobId: "",
    currentJobTab: "",
};

let infiniteLoadSeq = 0;

const LIVE_RECONNECT_MS = 2000;
const live = {ws: null, key: "", timer: null};

const JOB_TAB_ORDER = ["overview", "stats", "items", "requests", "logs"];
const JOB_TABS = new Set(JOB_TAB_ORDER);

const TAB_LABELS = {overview: "Overview", stats: "Stats", items: "Items", requests: "Requests", logs: "Logs"};
const TAB_COUNT_KEYS = {
    stats: "stats_count", items: "items_count", requests: "requests_count", logs: "logs_count",
};
const JOBS_PAGE_SIZE = 10;
const ITEMS_PAGE_SIZE = 20;
const REQUESTS_PAGE_SIZE = 20;
const LOGS_PAGE_SIZE = 25;

const CARD_ICONS = {
    jobs: '<path d="M4 7h16M4 12h16M4 17h10"/>',
    running: '<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l5.5-3.5z"/>',
    finished: '<path d="M9 12.5l2 2 4.5-4.5"/><circle cx="12" cy="12" r="9"/>',
    spiders: '<circle cx="6" cy="6" r="2"/><circle cx="18" cy="6" r="2"/><circle cx="12" cy="18" r="2"/><path d="M8 7l2 9M16 7l-2 9M7.5 6h9"/>',
    items: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
    requests: '<path d="M4 6h16v12H4z"/><path d="M4 10h16"/><path d="M8 14h4"/>',
    logs: '<path d="M6 5h12v14H6z"/><path d="M9 9h6M9 13h6M9 17h4"/>',
    errors: '<path d="M12 8v5"/><circle cx="12" cy="16" r="0.5" fill="currentColor"/><path d="M10.3 4.5h3.4L20 19H4L10.3 4.5z"/>',
    runtime: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    rate: '<path d="M4 14c2.5-4 5.5-6 8-6s5.5 2 8 6"/><path d="M12 8v8"/><path d="M9 11l3-3 3 3"/>',
};

const HOME_METRICS = [
    {label: "Total jobs", key: "total_jobs", variant: "jobs"},
    {label: "Running", key: "running", variant: "running"},
    {label: "Finished", key: "finished", variant: "finished"},
    {label: "Spiders", key: "spider_count", variant: "spiders"},
];

const JOB_METRICS = [
    {label: "Items", key: "items_count", variant: "items"},
    {label: "Requests", key: "requests_count", variant: "requests"},
    {label: "Errors", key: "errors_count", variant: "errors"},
    {label: "Logs", key: "logs_count", variant: "logs"},
];

const METRIC_VIEWS = {
    home: {ariaLabel: "Job statistics", cols6: false},
    job: {ariaLabel: "Job metrics", cols6: true},
};

const CARD_ICON_SVG_OPEN =
    '<span class="card-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">';

const JOBS_TABLE_COLSPAN = 2 + JOB_METRICS.length + 3;
const METRIC_NAV = {
    items: {tab: "items"},
    requests: {tab: "requests"},
    logs: {tab: "logs"},
    errors: {tab: "logs", level: "ERROR"},
    stats: {tab: "stats"},
};

const jobsTableColgroup = () =>
    `<col style="width:8%"><col style="width:13%">${JOB_METRICS.map(() => `<col style="width:7%">`).join("")}<col style="width:8%"><col style="width:13%"><col style="width:12%">`;

const jobNavLink = (jobId, label, nav = {tab: "overview"}, extraClass = "") => {
    const cls = extraClass ? `job-count-link ${extraClass}` : "job-count-link";
    return `<button type="button" class="${cls}" data-job-id="${esc(jobId)}" data-nav-tab="${nav.tab}" data-nav-req="${nav.req || ""}" data-nav-level="${nav.level || ""}">${label}</button>`;
};

const jobCountLink = (jobId, count, navKey) => {
    const nav = METRIC_NAV[navKey];
    return nav ? jobNavLink(jobId, fmtNum(count), nav) : fmtNum(count);
};

const jobsTableShell = (bodyRows) => {
    const metricHead = JOB_METRICS.map(({label, variant}) => `<th scope="col" class="col-num col-metric-${variant}">${label}</th>`).join("");
    return `<table class="data jobs-table"><colgroup>${jobsTableColgroup()}</colgroup><thead><tr><th scope="col" class="col-text col-job">Job</th><th scope="col" class="col-text col-spider">Spider</th>${metricHead}<th scope="col" class="col-text col-runtime">Runtime</th><th scope="col" class="col-text col-started">Initialized</th><th scope="col" class="col-text col-outcome">Outcome</th></tr></thead><tbody data-infinite-list="jobs">${bodyRows}</tbody></table>`;
};

const jobRowHtml = (j) => {
    const id = esc(j.job_id);
    const metrics = JOB_METRICS.map(({label, key, variant}) => `<td class="col-num col-metric-${variant}" data-label="${esc(label)}">${jobCountLink(j.job_id, j[key], variant)}</td>`).join("");
    return `<tr data-job-id="${id}"><td class="col-text col-job" data-label="Job">${jobNavLink(j.job_id, id, {tab: "overview"}, "mono")}</td><td class="col-text col-spider" data-label="Spider" title="${esc(j.spider_name)}">${esc(j.spider_name)}</td>${metrics}<td class="col-text col-runtime mono" data-label="Runtime">${esc(fmtRuntimeHms(j))}</td><td class="col-text col-started" data-label="Initialized">${fmtTime(j.started_at)}</td><td class="col-text col-outcome" data-label="Outcome">${outcomePill(j.finish_reason, j.status)}</td></tr>`;
};

const jobsTableBody = (jobs) =>
    jobs.items.map(jobRowHtml).join("") ||
    `<tr class="row-static"><td colspan="${JOBS_TABLE_COLSPAN}">${emptyState("📭", "No jobs yet", "Run a spider with ingest enabled, then refresh.")}</td></tr>`;

const HOME_JOBS_LIST_KEY = "jobs";

function homeJobsLoadedPages() {
    const container = view.querySelector("[data-infinite-container]");
    return Math.max(1, Number(container?.dataset?.[`${HOME_JOBS_LIST_KEY}Page`] || state.jobsPage || 1));
}

const HOME_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10.5L12 4l8 6.5V19a1 1 0 0 1-1 1h-5v-5.5H10V20H5a1 1 0 0 1-1-1v-8.5z"/></svg>';

const esc = (s) => String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

const fmtNum = (n) => {
    if (n == null || n === "") return "—";
    const x = Number(n);
    return Number.isFinite(x) ? x.toLocaleString() : esc(n);
};

const fmtTime = (v) => (v ? esc(String(v).replace("T", " ").slice(0, 19)) : "—");

const parseJobTime = (v) => {
    if (!v) return null;
    const d = new Date(String(v).includes("T") ? String(v) : String(v).replace(" ", "T"));
    return Number.isNaN(d.getTime()) ? null : d;
};

const fmtDuration = (secs) => {
    const s = Math.max(0, Math.round(secs));
    if (s < 60) return `${s}s`;
    const m = Math.floor(s / 60);
    const r = s % 60;
    if (m < 60) return r ? `${m}m ${r}s` : `${m}m`;
    const h = Math.floor(m / 60);
    const rm = m % 60;
    return rm ? `${h}h ${rm}m` : `${h}h`;
};

const fmtRuntimeHms = (job) => {
    let secs = Number(job.elapsed_seconds);
    const started = parseJobTime(job.started_at);
    if ((job.status || "").toLowerCase() === "running" && started) {
        secs = Math.max(Number.isFinite(secs) ? secs : 0, (Date.now() - started.getTime()) / 1000);
    } else if (!Number.isFinite(secs) || secs <= 0) {
        if (!started) return "—";
        secs = Math.max(0, (Date.now() - started.getTime()) / 1000);
    }
    const s = Math.max(0, Math.round(secs));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    return [h, m, r].map((n) => String(n).padStart(2, "0")).join(":");
};

const fmtJobElapsed = (job) => {
    let secs = Number(job.elapsed_seconds);
    const started = parseJobTime(job.started_at);
    if ((job.status || "").toLowerCase() === "running" && started) {
        secs = Math.max(Number.isFinite(secs) ? secs : 0, (Date.now() - started.getTime()) / 1000);
    }
    if (!Number.isFinite(secs) || secs <= 0) return started ? fmtDuration((Date.now() - started.getTime()) / 1000) : "—";
    return fmtDuration(secs);
};

const fmtJobRate = (job) => {
    const n = Number(job.items_per_min);
    if (!Number.isFinite(n)) return "—";
    const text = n.toLocaleString(undefined, {maximumFractionDigits: 1});
    return `${text} /min`;
};

const renderMetricCards = (data, mode) => {
    const {ariaLabel, cols6} = METRIC_VIEWS[mode];
    const specs =
        mode === "home"
            ? HOME_METRICS.map(({label, key, variant}) => ({label, value: data[key], variant}))
            : [
                ...JOB_METRICS.map(({label, key, variant}) => ({label, value: data[key], variant})),
                {label: "Elapsed", value: fmtJobElapsed(data), variant: "runtime"},
                {label: "Rate", value: fmtJobRate(data), variant: "rate"},
            ];
    const cards = specs
        .map(({label, value, variant}) => {
            const text = typeof value === "number" ? fmtNum(value) : esc(value);
            const icon = CARD_ICONS[variant] ? `${CARD_ICON_SVG_OPEN}${CARD_ICONS[variant]}</svg></span>` : "";
            return `<div class="dash-card dash-card--${variant}"><div class="dash-card-header">${icon}<label>${esc(label)}</label></div><strong>${text}</strong></div>`;
        })
        .join("");
    const cols = cols6 ? " dash-grid--cols-6" : "";
    return `<div class="dash-grid dash-grid--glass${cols}" role="region" aria-label="${esc(ariaLabel)}">${cards}</div>`;
};

const jobIdPath = (jobId) => String(jobId ?? "")
    .split("/")
    .map((part) => encodeURIComponent(part))
    .join("/");

const jobApiPath = (jobId, suffix = "") => `/api/jobs/${jobIdPath(jobId)}${suffix}`;

const jobHash = (jobId, tab, {req = "", level = "", q = ""} = {}) => {
    const params = new URLSearchParams({tab});
    if (req) params.set("req", req);
    if (level) params.set("level", level);
    if (q) params.set("q", q);
    return `#/job/${jobIdPath(jobId)}?${params}`;
};

const jobTabHashOpts = (tab) => {
    if (tab === "items") return {q: state.itemsSearch};
    if (tab === "logs") return {level: state.logLevel, q: state.logsSearch};
    if (tab === "requests") return {req: state.requestFilter};
    return {};
};

const goJobTab = (jobId, tab, opts = null) => {
    Object.keys(state.jobPage).forEach((k) => {
        state.jobPage[k] = 1;
    });
    setHash(jobHash(jobId, tab, opts ?? jobTabHashOpts(tab)));
};

const statusPill = (status) => {
    const s = (status || "unknown").toLowerCase();
    const cls = s === "finished" ? "finished" : s === "running" ? "running" : "muted";
    return `<span class="pill ${cls}">${esc(s)}</span>`;
};

const OUTCOME_OK = new Set(["finished", "closespider_itemcount", "closespider_pagecount"]);
const OUTCOME_WARN = new Set([
    "shutdown",
    "cancelled",
    "closespider_timeout",
    "closespider_timeout_no_item",
    "closespider_pagecount_no_item",
]);
const OUTCOME_BAD = new Set([
    "memusage_exceeded",
    "closespider_errorcount",
    "start_error",
    "robotstxt_denied",
]);

const outcomeTone = (reason) => {
    const r = String(reason).toLowerCase();
    if (OUTCOME_OK.has(r)) return "finished";
    if (OUTCOME_WARN.has(r)) return "warn";
    if (OUTCOME_BAD.has(r)) return "bad";
    if (/memusage|oom|kill|exceeded|denied|errorcount|start_error|failed/.test(r)) return "bad";
    if (/timeout|cancel|shutdown/.test(r)) return "warn";
    return "muted";
};

const outcomePill = (reason, status) => {
    if (reason == null || reason === "") {
        const s = (status || "running").toLowerCase();
        if (s === "finished") {
            return `<span class="pill finished">finished</span>`;
        }
        return `<span class="pill running">running</span>`;
    }
    const r = String(reason).toLowerCase();
    const cls = outcomeTone(r);
    return `<span class="pill ${cls}" title="${esc(r)}">${esc(r)}</span>`;
};

const skeletonHtml = () => `<div class="panel skeleton-panel"><div class="skeleton-line w40"></div><div class="skeleton-line w60"></div><div class="skeleton-line w80"></div></div>`;

const emptyState = (icon, title, hint) => `<div class="empty-state"><div class="empty-state-icon">${icon}</div><p><strong>${esc(title)}</strong></p>${hint ? `<p>${esc(hint)}</p>` : ""}</div>`;

const jobsPageErrorHtml = (message) => `<div class="jobs-board">${breadcrumbHomeOnly()}<div class="panel jobs-panel jobs-panel--error"><div class="error-banner error-banner--page" role="alert"><p class="error-banner-title">Could not load jobs</p><p class="error-banner-detail">${esc(message)}</p></div></div></div>`;

const tabToolbar = (inner = "") => `<div class="tab-toolbar"><div class="tab-toolbar-start">${inner}</div></div>`;

const tabToolbarSpacer = () => tabToolbar();

const jobStaticTabHtml = (panel) => `${tabToolbarSpacer()}<div class="items-list">${panel}</div>`;

const infiniteListBody = (listKey, chunk, empty) => chunk ? `<div class="items-list" data-infinite-list="${listKey}">${chunk}</div>` : emptyState(...empty);

const jobListQuery = (page, pageSize, extra = {}) => {
    const q = new URLSearchParams({page: String(page), page_size: String(pageSize)});
    Object.entries(extra).forEach(([k, v]) => {
        if (v != null && v !== "") q.set(k, String(v));
    });
    return q;
};

const jobsPanelFiltersHtml = () => `<div class="panel-head"><div><h2>Recent jobs</h2></div><div class="toolbar"><div class="field"><label for="filter-spider">Spider</label><input type="search" id="filter-spider" placeholder="Filter by name…" value="${esc(state.jobsFilter.spider)}" autocomplete="off" /></div><div class="field"><label for="filter-status">Status</label><select id="filter-status"><option value="">All</option><option value="running" ${state.jobsFilter.status === "running" ? "selected" : ""}>Running</option><option value="finished" ${state.jobsFilter.status === "finished" ? "selected" : ""}>Finished</option></select></div></div></div>`;

const HOME_JOBS_CFG = {
    key: HOME_JOBS_LIST_KEY,
    pageSize: JOBS_PAGE_SIZE,
    loadingLabel: "jobs",
    url(ctx, page) {
        const {q} = filterParams({page: String(page), page_size: String(JOBS_PAGE_SIZE)});
        return `/api/jobs?${q}`;
    },
    renderChunk(data) {
        return data.items.map(jobRowHtml).join("");
    },
    buildShell(chunk, _data, footer) {
        const body = chunk || jobsTableBody({items: []});
        return `<div class="table-wrap">${jobsTableShell(body)}</div>${footer}`;
    },
    afterPage() {
        syncLive();
    },
};

const tabSearchField = (id, label, value, placeholder, {wide = false} = {}) =>
    `<div class="field tab-search-field${wide ? " tab-search-field--wide" : ""}"><input type="search" id="${id}" aria-label="${esc(label)}" placeholder="${esc(placeholder)}" value="${esc(value)}" autocomplete="off" spellcheck="false" /></div>`;

function bindTabSearch(container, reset, {inputId, getValue, setValue, jobId, tab}) {
    if (!reset) return;
    const input = container.querySelector(inputId);
    if (!input || input.dataset.searchBound === "1") return;
    input.dataset.searchBound = "1";
    let timer;
    input.addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(async () => {
            const v = input.value.trim();
            if (v === getValue()) return;
            setValue(v);
            state.jobPage[tab === "items" ? "items" : "logs"] = 1;
            syncJobHashQuiet(jobId, tab);
            await reloadJobListTab(tab, jobId);
        }, 300);
    });
}

function bindJobsFilters(onChange) {
    const spiderInput = view.querySelector("#filter-spider");
    let spiderTimer;
    spiderInput?.addEventListener("keyup", () => {
        clearTimeout(spiderTimer);
        spiderTimer = setTimeout(() => {
            const v = spiderInput.value.trim();
            if (v === state.jobsFilter.spider) return;
            state.jobsFilter.spider = v;
            state.jobsPage = 1;
            onChange({keepSpiderFocus: true});
        }, 300);
    });
    view.querySelector("#filter-status")?.addEventListener("change", (e) => {
        state.jobsFilter.status = e.target.value;
        state.jobsPage = 1;
        onChange();
    });
}

const bindOnReset = (container, reset, pairs) => {
    if (!reset) return;
    pairs.forEach(([sel, type, fn]) => container.querySelector(sel)?.addEventListener(type, fn));
};

function liveSubscribePayload() {
    if (state.jobsLoadError || document.hidden || !modal.hidden) return null;
    const route = parseRoute();
    if (route.name === "jobs") {
        const loadedPages = homeJobsLoadedPages();
        return {
            op: "subscribe",
            channel: "home",
            page: 1,
            page_size: JOBS_PAGE_SIZE * loadedPages,
            status: state.jobsFilter.status || null,
            spider: state.jobsFilter.spider || null,
        };
    }
    if (route.name === "job") {
        return {op: "subscribe", channel: "job", job_id: route.jobId};
    }
    return null;
}

function liveSend(msg) {
    if (live.ws?.readyState === WebSocket.OPEN) live.ws.send(JSON.stringify(msg));
}

function releaseLiveSocket(ws) {
    if (!ws) return;
    ws.onopen = null;
    ws.onmessage = null;
    ws.onerror = null;
    if (ws.readyState === WebSocket.OPEN) {
        ws.onclose = null;
        ws.close();
    } else if (ws.readyState === WebSocket.CONNECTING) {
        ws.onclose = null;
        ws.addEventListener("open", () => ws.close(), {once: true});
    }
}

function liveClose() {
    clearTimeout(live.timer);
    live.timer = null;
    if (live.ws) {
        releaseLiveSocket(live.ws);
        live.ws = null;
    }
    live.key = "";
}

function patchJobLive(job) {
    patchJobSummary(job);
    const statusEl = view.querySelector(".tabs-status");
    if (statusEl) statusEl.innerHTML = statusPill(job.status);
    patchOverviewLive(job);
}

function patchHomeLive(jobs, dashboard) {
    const board = view.querySelector(".jobs-board:not(.job-board)");
    const dashGrid = board?.querySelector(".dash-grid--glass");
    const container = board?.querySelector("[data-infinite-container]");
    const tbody = container?.querySelector('[data-infinite-list="jobs"]');
    if (!dashGrid || !tbody || !container) return;
    dashGrid.outerHTML = renderMetricCards(dashboard, "home");
    tbody.innerHTML = jobs.items.length ? jobs.items.map(jobRowHtml).join("") : jobsTableBody({items: []});
    const loaded = jobs.items.length;
    const done = loaded >= jobs.total;
    container.dataset[`${HOME_JOBS_LIST_KEY}Page`] = String(Math.ceil(loaded / JOBS_PAGE_SIZE) || 1);
    container.dataset[`${HOME_JOBS_LIST_KEY}Done`] = done ? "1" : "";
    state.jobsPage = Number(container.dataset[`${HOME_JOBS_LIST_KEY}Page`]);
    patchInfiniteFooter(container, loaded, jobs.total, done);
    setupInfiniteScroll(container, !done, () => loadInfinitePage(container, null, HOME_JOBS_CFG, false));
}

function onLiveMessage(msg) {
    if (msg.error || !msg.channel || !liveSubscribePayload()) return;
    const route = parseRoute();
    if (msg.channel === "home" && route.name === "jobs") {
        patchHomeLive(msg.jobs, msg.dashboard);
    } else if (
        msg.channel === "job" &&
        route.name === "job" &&
        msg.job &&
        String(msg.job.job_id) === String(route.jobId)
    ) {
        patchJobLive(msg.job);
    }
}

function syncLive() {
    const sub = liveSubscribePayload();
    if (!sub) {
        liveClose();
        return;
    }
    const key = JSON.stringify(sub);
    const rs = live.ws?.readyState;
    if (rs === WebSocket.OPEN) {
        if (key !== live.key) {
            live.key = key;
            liveSend(sub);
        }
        return;
    }
    if (rs === WebSocket.CONNECTING || rs === WebSocket.CLOSING) {
        live.key = key;
        return;
    }
    live.key = key;
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    live.ws = new WebSocket(`${proto}//${location.host}/ws/live`);
    live.ws.onopen = () => {
        const current = liveSubscribePayload();
        if (!current) {
            liveClose();
            return;
        }
        live.key = JSON.stringify(current);
        liveSend(current);
    };
    live.ws.onmessage = (ev) => {
        try {
            onLiveMessage(JSON.parse(ev.data));
        } catch {
            /* ignore */
        }
    };
    live.ws.onclose = () => {
        live.ws = null;
        if (liveSubscribePayload()) {
            live.timer = setTimeout(syncLive, LIVE_RECONNECT_MS);
        }
    };
}

function liveSetPaused(paused) {
    liveSend({op: "pause", paused});
    if (!paused) syncLive();
}

function teardownInfiniteScroll() {
    state.scrollObserver?.disconnect();
    state.scrollObserver = null;
    state.scrollLoading = false;
    view.querySelectorAll(".overview-chart").forEach((canvas) => destroyOverviewChart(canvas));
}

function infiniteFooter(loaded, total) {
    const msg = `Showing ${fmtNum(loaded)} of ${fmtNum(total)} · scroll for more`;
    return `<div class="infinite-footer" data-infinite-footer><span class="infinite-count">${msg}</span><span class="infinite-spinner" role="status" aria-label="Loading more"></span><div class="infinite-sentinel" aria-hidden="true"></div></div>`;
}

function setupInfiniteScroll(container, hasMore, onLoadMore) {
    state.scrollObserver?.disconnect();
    const sentinel = container.querySelector(".infinite-sentinel");
    if (!hasMore || !sentinel) {
        state.scrollObserver = null;
        return;
    }
    state.scrollObserver = new IntersectionObserver((entries) => {
        if (!entries.some((e) => e.isIntersecting) || state.scrollLoading) return;
        onLoadMore();
    }, {root: null, rootMargin: "320px 0px", threshold: 0});
    state.scrollObserver.observe(sentinel);
}

function setInfiniteLoading(container, loading) {
    state.scrollLoading = loading;
    container.querySelector("[data-infinite-footer]")?.classList.toggle("is-loading", loading);
}

function patchInfiniteFooter(container, loaded, total, done) {
    const foot = container.querySelector("[data-infinite-footer]");
    if (done) {
        foot?.remove();
        return;
    }
    const html = infiniteFooter(loaded, total);
    if (foot) foot.outerHTML = html; else if (total) container.insertAdjacentHTML("beforeend", html);
}

async function loadInfinitePage(container, ctx, cfg, reset = false) {
    const {key, pageSize, url, loadingLabel, renderChunk, buildShell, afterPage} = cfg;
    const loadId = ++infiniteLoadSeq;
    if (!reset) {
        if (state.scrollLoading) return;
        if (container.dataset[`${key}Done`] === "1") return;
    }

    const page = reset ? 1 : Number(container.dataset[`${key}Page`] || 0) + 1;
    if (reset) {
        if (key === "items") syncExpandedItemNests(container, "save");
        container.dataset[`${key}Page`] = "0";
        container.dataset[`${key}Done`] = "";
        container.innerHTML = `<div class="empty">Loading ${loadingLabel}…</div>`;
    }

    setInfiniteLoading(container, true);
    let data;
    try {
        data = await api(url(ctx, page));
    } catch (err) {
        if (loadId !== infiniteLoadSeq) return;
        if (reset) container.innerHTML = `<div class="error-banner">${esc(err.message)}</div>`;
        setInfiniteLoading(container, false);
        return;
    }
    if (loadId !== infiniteLoadSeq) return;

    const pageSz = data.page_size || pageSize;
    const base = (data.page - 1) * pageSz;
    const chunk = renderChunk(data, base, container);
    const loaded = base + data.items.length;
    const done = data.page >= data.pages;
    const footer = data.total && !done ? infiniteFooter(loaded, data.total) : "";

    if (reset) {
        container.innerHTML = buildShell(chunk, data, footer);
    } else {
        container.querySelector(`[data-infinite-list="${key}"]`)?.insertAdjacentHTML("beforeend", chunk);
        patchInfiniteFooter(container, loaded, data.total, done);
    }
    if (key === "items") syncExpandedItemNests(container, "restore");

    container.dataset[`${key}Page`] = String(data.page);
    container.dataset[`${key}Done`] = done ? "1" : "";
    state.jobPage[key] = data.page;
    if (key === HOME_JOBS_LIST_KEY) state.jobsPage = data.page;
    afterPage?.(container, ctx, {reset, data});
    setInfiniteLoading(container, false);
    setupInfiniteScroll(container, !done, () => loadInfinitePage(container, ctx, cfg, false));
}

function patchJobSummary(job) {
    const grid = view.querySelector(".job-board .dash-grid--glass");
    if (grid) {
        grid.outerHTML = renderMetricCards(job, "job");
    }
    view.querySelectorAll(".tab[data-tab]").forEach((btn) => {
        const countKey = TAB_COUNT_KEYS[btn.dataset.tab];
        if (!countKey) return;
        const val = fmtNum(job[countKey]);
        let badge = btn.querySelector(".tab-badge");
        if (badge) badge.textContent = val; else {
            btn.insertAdjacentHTML("beforeend", `<span class="tab-badge">${val}</span>`);
        }
    });
}

const filterSelect = (id, label, value, options) => `<select id="${id}" aria-label="${label}">${options
    .map(([v, t]) => `<option value="${v}"${value === v ? " selected" : ""}>${t}</option>`)
    .join("")}</select>`;

const LOG_LEVEL_OPTS = [["", "All levels"], ["ERROR", "ERROR"], ["WARNING", "WARNING"], ["INFO", "INFO"], ["DEBUG", "DEBUG"],];

const REQ_FILTER_OPTS = [["", "All requests"], ["ok", "Successful only"], ["fail", "Failed only"],];

const filterParams = (base = {}) => {
    const q = new URLSearchParams(base);
    const dq = new URLSearchParams();
    for (const key of ["status", "spider"]) {
        if (state.jobsFilter[key]) {
            q.set(key, state.jobsFilter[key]);
            dq.set(key, state.jobsFilter[key]);
        }
    }
    return {q, dq};
};

const breadcrumbHomeOnly = () => `<nav class="breadcrumb" aria-label="Breadcrumb"><span class="breadcrumb-home is-current" aria-current="page" title="Home">${HOME_ICON}</span></nav>`;

const breadcrumbForJob = (spiderName, jobId) => {
    const spider = spiderName || "Job";
    const spiderQ = encodeURIComponent(spider);
    return `<nav class="breadcrumb" aria-label="Breadcrumb"><a href="#/" class="breadcrumb-home" aria-label="Home" title="Home">${HOME_ICON}</a><span class="breadcrumb-sep">/</span><a href="#/?spider=${spiderQ}" class="breadcrumb-parent breadcrumb-link">${esc(spider)}</a><span class="breadcrumb-sep">/</span><button type="button" class="job-id-copy breadcrumb-job-id" data-copy="${esc(jobId)}" title="Click to copy job id">${esc(jobId)}</button></nav>`;
};

const jobsBoardStack = (inner) => `<div class="jobs-board__stack">${inner}</div>`;

const highlightJson = (obj) => JSON.stringify(obj, null, 2).replace(/("(?:\\.|[^"\\])*")(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g, (match, str, colon, bool) => {
    if (colon) return `<span class="json-key">${str}</span>${colon}`;
    if (bool) return `<span class="json-bool">${bool}</span>`;
    if (match === "null") return `<span class="json-null">null</span>`;
    if (/^-?\d/.test(match)) return `<span class="json-num">${match}</span>`;
    return `<span class="json-str">${match}</span>`;
});

function initTheme() {
    const saved = localStorage.getItem("ingest-dashboard-theme");
    document.documentElement.setAttribute("data-theme", saved === "light" ? "light" : "dark");
}

function toggleTheme() {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("ingest-dashboard-theme", next);
}

initTheme();
$("theme-toggle")?.addEventListener("click", toggleTheme);

view.addEventListener("click", (e) => {
    const jobNav = e.target.closest(".job-count-link");
    if (jobNav?.dataset.jobId) {
        e.preventDefault();
        e.stopPropagation();
        goJobTab(jobNav.dataset.jobId, jobNav.dataset.navTab || "overview", {
            req: jobNav.dataset.navReq || "", level: jobNav.dataset.navLevel || "",
        });
        return;
    }
    const nestBtn = e.target.closest(".item-nest-toggle");
    if (nestBtn) {
        e.preventDefault();
        e.stopPropagation();
        const wrap = nestBtn.closest(".item-nest-collapse");
        if (wrap) setNestCollapsed(wrap, nestBtn.classList.contains("item-nest-toggle--collapse"));
        return;
    }
    const btn = e.target.closest(".log-more");
    if (!btn) return;
    const box = btn.closest(".log-msg--expandable");
    const full = box?.querySelector(".log-msg-full");
    if (!full) return;
    const on = box.classList.toggle("is-expanded");
    btn.closest(".log-row")?.classList.toggle("is-expanded", on);
    btn.textContent = on ? "Less" : "More";
    full.hidden = !on;
});
const copyYear = $("copy-year");
if (copyYear) copyYear.textContent = String(new Date().getFullYear());

const formatApiError = (detail, fallback) => {
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail)) {
        return detail
            .map((d) => (d && typeof d === "object" && d.msg ? d.msg : String(d ?? "")))
            .filter(Boolean)
            .join("; ");
    }
    if (detail && typeof detail === "object" && detail.message) return String(detail.message);
    return fallback;
};

async function api(path) {
    const res = await fetch(path, {cache: "no-store"});
    if (!res.ok) {
        let detail = res.statusText || "Request failed";
        const raw = await res.text();
        if (raw) {
            try {
                detail = formatApiError(JSON.parse(raw).detail, detail);
            } catch (_) {
                detail = raw.trim() || detail;
            }
        }
        throw new Error(detail || "Request failed");
    }
    return res.json();
}

const parseRoute = () => {
    const hash = location.hash.replace(/^#/, "") || "/";
    const [pathPart, queryPart] = hash.split("?");
    const params = new URLSearchParams(queryPart || "");
    if (pathPart.startsWith("/job/")) {
        const tabParam = params.get("tab") || "items";
        const tab = JOB_TABS.has(tabParam) ? tabParam : "items";
        const req = params.get("req");
        const level = params.get("level");
        const searchQ = params.get("q") || "";
        const rawId = pathPart.slice("/job/".length).replace(/\/+$/, "");
        return {
            name: "job",
            jobId: decodeURIComponent(rawId),
            tab,
            req: req === "ok" || req === "fail" ? req : "",
            logLevel: level ? level.toUpperCase() : "",
            searchQ,
        };
    }
    return {
        name: "jobs", spider: params.get("spider") || "", status: params.get("status") || "",
    };
};

const setHash = (path) => {
    if (location.hash !== path) location.hash = path;
};

/** Update job hash in the URL without firing ``hashchange`` (keeps search focus). */
function syncJobHashQuiet(jobId, tab) {
    const path = jobHash(jobId, tab, jobTabHashOpts(tab));
    if (location.hash === path) return;
    history.replaceState(null, "", `${location.pathname}${location.search}${path}`);
}

function openModal(title, obj) {
    modalTitle.textContent = title;
    state.modalRaw = JSON.stringify(obj, null, 2);
    modalBody.innerHTML = highlightJson(obj);
    modalCopy?.classList.remove("is-copied");
    modal.hidden = false;
    liveSetPaused(true);
}

function closeModal() {
    modal.hidden = true;
    modalCopy?.classList.remove("is-copied");
    liveSetPaused(false);
}

modal.querySelectorAll("[data-close]").forEach((el) => el.addEventListener("click", closeModal));
modalCopy?.addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(state.modalRaw);
        modalCopy.classList.add("is-copied");
        clearTimeout(modalCopyTimer);
        modalCopyTimer = setTimeout(() => modalCopy.classList.remove("is-copied"), 2000);
    } catch (_) {
        /* ignore */
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    closeModal();
    setConnOpen(false);
});

function renderConnection(info) {
    if (!connTitle || !connBody) return;
    connTitle.textContent = "Connection";
    const rows = [["Type", info.destination === "database" ? info.kind : "search"], ["Endpoint", info.display_url], info.schema ? ["Schema", info.schema] : null, ["Jobs table", info.jobs_table], ["Items table", info.items_table],]
        .filter(Boolean)
        .map(([k, v]) => {
            const val = k === "Type"
                ? `<span class="chip chip-muted">${esc(String(v).toLowerCase())}</span>`
                : `<span class="mono">${esc(v)}</span>`;
            return `<div class="conn-row"><dt>${esc(k)}</dt><dd>${val}</dd></div>`;
        })
        .join("");
    connBody.innerHTML = rows || '<p class="conn-empty">No connection info</p>';
}

function setConnOpen(open) {
    if (!connWrap || !connBtn || !connPopover) return;
    connWrap.classList.toggle("open", open);
    connBtn.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) connPopover.removeAttribute("hidden"); else connPopover.setAttribute("hidden", "");
}

if (connBtn && connWrap) {
    connBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        setConnOpen(!connWrap.classList.contains("open"));
    });
    document.addEventListener("click", (e) => {
        if (!connWrap.contains(e.target)) setConnOpen(false);
    });
}

let healthInfo = null;

async function loadHealth() {
    if (healthInfo) {
        renderConnection(healthInfo);
        return;
    }
    try {
        healthInfo = await api("/api/health");
        renderConnection(healthInfo);
    } catch {
        if (connBody) connBody.innerHTML = '<p class="conn-empty">Could not load connection</p>';
    }
}

function bindJobIdCopy(root) {
    root.querySelectorAll(".job-id-copy").forEach((btn) => {
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            navigator.clipboard.writeText(btn.dataset.copy || "").catch(() => {
            });
            btn.classList.add("is-copied");
            btn.setAttribute("title", "Copied!");
            setTimeout(() => {
                btn.classList.remove("is-copied");
                btn.setAttribute("title", "Click to copy");
            }, 1600);
        });
    });
}

const statusCodeClass = (code) => {
    const n = Number(code);
    if (!Number.isFinite(n)) return "";
    if (n >= 200 && n < 400) return "ok";
    if (n < 500) return "warn";
    return "bad";
};

async function renderJobs({keepSpiderFocus = false} = {}) {
    teardownInfiniteScroll();
    let spiderCaret = null;
    if (keepSpiderFocus) {
        const active = view.querySelector("#filter-spider");
        if (active && document.activeElement === active) {
            spiderCaret = {start: active.selectionStart, end: active.selectionEnd};
        }
    } else {
        view.innerHTML = skeletonHtml();
    }
    const {dq} = filterParams();
    try {
        const dash = await api(`/api/dashboard?${dq}`);
        state.jobsLoadError = null;
        view.innerHTML = `<div class="jobs-board">${breadcrumbHomeOnly()}${jobsBoardStack(`${renderMetricCards(dash, "home")}<div class="panel jobs-panel">${jobsPanelFiltersHtml()}<div class="jobs-infinite" data-infinite-container></div></div>`)}</div>`;
        bindJobsFilters((opts) => renderJobs(opts));
        if (spiderCaret) {
            const el = view.querySelector("#filter-spider");
            if (el) {
                el.focus();
                el.setSelectionRange(spiderCaret.start, spiderCaret.end);
            }
        }
        const listRoot = view.querySelector("[data-infinite-container]");
        await loadInfinitePage(listRoot, null, HOME_JOBS_CFG, true);
    } catch (err) {
        const message = err?.message || "Request failed";
        state.jobsLoadError = message;
        view.innerHTML = jobsPageErrorHtml(message);
        liveClose();
    }
}

const jobTabHtml = (name, active, job) => {
    const countKey = TAB_COUNT_KEYS[name];
    const badge = countKey != null ? `<span class="tab-badge">${fmtNum(job[countKey])}</span>` : "";
    return `<button type="button" role="tab" class="tab ${active ? "active" : ""}" data-tab="${name}" aria-selected="${active ? "true" : "false"}"><span class="tab-label">${TAB_LABELS[name]}</span>${badge}</button>`;
};

async function renderJob(jobId, tab) {
    teardownInfiniteScroll();
    view.innerHTML = skeletonHtml();
    try {
        const job = await api(jobApiPath(jobId));
        const tabs = JOB_TAB_ORDER.map((t) => jobTabHtml(t, t === tab, job)).join("");
        view.innerHTML = `<div class="jobs-board job-board">${breadcrumbForJob(job.spider_name || "Job", job.job_id)}${jobsBoardStack(`${renderMetricCards(job, "job")}<div class="panel panel--tabs job-detail-panel"><div class="tab-frame"><div class="tabs-row"><nav class="tabs" role="tablist" aria-label="Job sections">${tabs}</nav><div class="tabs-status">${statusPill(job.status)}</div></div><div id="tab-body" class="tab-body" role="tabpanel"></div></div></div>`)}</div>`;
        bindJobIdCopy(view);
        view.querySelectorAll(".tab").forEach((btn) => {
            btn.addEventListener("click", () => goJobTab(jobId, btn.dataset.tab, jobTabHashOpts(btn.dataset.tab)));
        });
        const body = view.querySelector("#tab-body");
        const tabRender = {
            overview: async () => renderOverviewTab(body, job),
            stats: () => renderStatsTab(body, job),
            items: () => renderItemsTab(body, jobId),
            requests: () => renderRequestsTab(body, jobId),
            logs: () => renderLogsTab(body, jobId),
        };
        await tabRender[tab]?.();
        state.currentJobId = jobId;
        state.currentJobTab = tab;
        syncLive();
    } catch (err) {
        view.innerHTML = `<div class="error-banner">${esc(err.message)}</div>`;
        liveClose();
    }
}

/** Collapse toggle when sibling count exceeds this (5+ rows). */
const ITEM_NEST_COLLAPSE_AT = 4;

const nestChevronSvg = (d) => `<span class="item-nest-chevron" aria-hidden="true"><svg class="item-nest-chevron-svg" viewBox="0 0 16 16" width="13" height="13"><path d="${d}" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/></svg></span>`;

const NEST_ICON = {
    expand: nestChevronSvg("M6 3.5 10.5 8 6 12.5"), collapse: nestChevronSvg("M3.5 10 8 5.5 12.5 10"),
};

function isItemObject(v) {
    return v !== null && typeof v === "object" && !Array.isArray(v);
}

function isScalarItem(v) {
    return !isItemObject(v) && !Array.isArray(v);
}

function wrapCollapsibleNest(rows, {nestPath = "", badgeCount = rows.length} = {}) {
    if (rows.length <= ITEM_NEST_COLLAPSE_AT) return rows.join("");
    const label = esc(badgeCount === 1 ? "Expand 1 item" : `Expand ${badgeCount} items`);
    const pathAttr = nestPath ? ` data-nest-path="${esc(nestPath)}"` : "";
    const body = rows.join("");
    return `<div class="item-nest-collapse" data-collapsed="true"${pathAttr}>
    <button type="button" class="item-nest-toggle item-nest-toggle--expand" aria-expanded="false">${NEST_ICON.expand} ${label}</button>
    <div class="item-nest-body">${body}</div>
    <button type="button" class="item-nest-toggle item-nest-toggle--collapse" aria-expanded="false">${NEST_ICON.collapse} Collapse</button>
  </div>`;
}

function setNestCollapsed(wrap, collapsed) {
    wrap.dataset.collapsed = collapsed ? "true" : "false";
    const path = wrap.dataset.nestPath;
    if (path) (collapsed ? state.expandedItemNests.delete(path) : state.expandedItemNests.add(path));
    const open = String(!collapsed);
    wrap.querySelector(".item-nest-toggle--expand")?.setAttribute("aria-expanded", open);
    wrap.querySelector(".item-nest-toggle--collapse")?.setAttribute("aria-expanded", open);
}

function syncExpandedItemNests(container, mode) {
    if (mode === "save") {
        container.querySelectorAll('.item-nest-collapse[data-collapsed="false"]').forEach((el) => {
            if (el.dataset.nestPath) state.expandedItemNests.add(el.dataset.nestPath);
        });
        return;
    }
    state.expandedItemNests.forEach((path) => {
        const el = container.querySelector(`.item-nest-collapse[data-nest-path="${CSS.escape(path)}"]`);
        if (el) setNestCollapsed(el, false);
    });
}

function formatItemValue(v) {
    if (v === null || v === undefined) return '<span class="item-placeholder">N/A</span>';
    if (typeof v === "boolean") return esc(String(v));
    if (typeof v === "number") return esc(String(v));
    const s = String(v);
    if (/^https?:\/\//i.test(s)) {
        return `<a href="${esc(s)}" target="_blank" rel="noopener">${esc(s)}</a>`;
    }
    return esc(s);
}

function itemNestShell(inner, depth, root = false) {
    const cls = root ? "item-nest item-nest--root" : "item-nest";
    return `<div class="${cls}" style="--nest:${depth}">${inner}</div>`;
}

function itemNestEntries(entries, depth, nestPath) {
    const blocks = entries.map(([k, v]) => itemFieldBlock(k, v, depth, `${nestPath}/${k}`));
    return wrapCollapsibleNest(blocks, {nestPath, badgeCount: entries.length});
}

function itemArrayRow(el, depth, path) {
    if (isItemObject(el)) {
        return `<div class="item-nest-group">${itemNestEntries(Object.entries(el), depth, path)}</div>`;
    }
    if (Array.isArray(el)) return itemNestShell(itemArrayInner(el, depth, path), depth);
    return `<div class="item-scalar">${formatItemValue(el)}</div>`;
}

function itemArrayInner(value, depth, nestPath) {
    if (!value.length) return '<span class="item-placeholder">[]</span>';
    let rows;
    if (value.every(isItemObject)) {
        rows = value.map((obj, i) => itemArrayRow(obj, depth + 1, `${nestPath}/${i}`));
    } else if (value.every(isScalarItem)) {
        rows = value.map((el) => `<div class="item-scalar">${formatItemValue(el)}</div>`);
    } else {
        rows = value.map((el, i) => itemArrayRow(el, depth + 1, `${nestPath}/${i}`));
    }
    return wrapCollapsibleNest(rows, {nestPath, badgeCount: rows.length});
}

function itemFieldBlock(key, value, depth, nestPath) {
    const k = `<div class="item-k">${esc(key)}</div>`;
    if (Array.isArray(value)) {
        if (!value.length) return `<div class="item-field">${k}<div class="item-v"><span class="item-placeholder">[]</span></div></div>`;
        return `<div class="item-field item-field--branch">${k}${itemNestShell(itemArrayInner(value, depth + 1, nestPath), depth)}</div>`;
    }
    if (isItemObject(value)) {
        if (!Object.keys(value).length) return `<div class="item-field">${k}<div class="item-v"><span class="item-placeholder">{}</span></div></div>`;
        return `<div class="item-field item-field--branch">${k}${itemNestShell(itemNestEntries(Object.entries(value), depth + 1, nestPath), depth)}</div>`;
    }
    return `<div class="item-field">${k}<div class="item-v">${formatItemValue(value)}</div></div>`;
}

function itemValueCell(value, depth = 0, nestPath = "root") {
    if (Array.isArray(value)) {
        return value.length ? itemNestShell(itemArrayInner(value, depth + 1, nestPath), depth, true) : '<span class="item-placeholder">[]</span>';
    }
    if (isItemObject(value)) {
        return Object.keys(value).length ? itemNestShell(itemNestEntries(Object.entries(value), depth + 1, nestPath), depth, true) : '<span class="item-placeholder">{}</span>';
    }
    return formatItemValue(value);
}

function itemFieldsTable(item, itemIndex) {
    const root = isItemObject(item) ? item : {value: item};
    const keys = Object.keys(root);
    if (!keys.length) {
        return '<p class="item-empty-fields">No fields</p>';
    }
    const rows = Object.entries(root)
        .map(([k, v]) => `<tr class="item-root-row"><th scope="row">${esc(k)}</th><td class="item-root-val">${itemValueCell(v, 0, `i${itemIndex}/${k}`)}</td></tr>`)
        .join("");
    return `<table class="item-fields"><tbody>${rows}</tbody></table>`;
}

function itemPanelHtml(row, itemIndex) {
    return `<article class="item-panel"><header class="item-panel-head"><div class="item-panel-title"><span class="item-panel-label">Item</span> <span class="item-panel-id">${esc(itemIndex)}</span><time class="item-panel-time">${fmtTime(row.created_at)}</time></div><button type="button" class="btn btn-sm btn-ghost item-json-btn" data-json-idx="${itemIndex}">JSON</button></header>${itemFieldsTable(row.item, itemIndex)}</article>`;
}

function bindItemJsonButtons(container) {
    if (!container._itemsData) container._itemsData = [];
    container.querySelectorAll(".item-json-btn[data-json-idx]").forEach((btn) => {
        if (btn.dataset.bound) return;
        btn.dataset.bound = "1";
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const row = container._itemsData[Number(btn.dataset.jsonIdx)];
            if (row) openModal("Item JSON", row.item);
        });
    });
}

const itemsToolbar = () =>
    tabToolbar(
        tabSearchField("items-search", "Search items", state.itemsSearch, "Search…", {wide: true}),
    );

const ITEMS_TAB = {
    key: "items",
    pageSize: ITEMS_PAGE_SIZE,
    loadingLabel: "items",
    url: (ctx, page) =>
        `${jobApiPath(ctx)}/items?${jobListQuery(page, ITEMS_PAGE_SIZE, {q: state.itemsSearch || null})}`,
    renderChunk(data, base, container) {
        if (!container._itemsData) container._itemsData = [];
        return data.items
            .map((row, i) => {
                const idx = base + i;
                container._itemsData[idx] = row;
                return itemPanelHtml(row, idx);
            })
            .join("");
    },
    listHostHtml(chunk, data, footer) {
        const empty = state.itemsSearch
            ? ["📦", "No matching items", "Try a different search term."]
            : ["📦", "No items", "This job has not scraped any items yet."];
        const body = chunk
            ? infiniteListBody("items", chunk, empty)
            : data.total > 0
              ? infiniteListBody("items", chunk, empty)
              : emptyState(...empty);
        return `${body}${footer}`;
    },
    buildShell(chunk, data, footer) {
        return `${itemsToolbar()}<div class="tab-list-host" data-tab-list-host>${ITEMS_TAB.listHostHtml(chunk, data, footer)}</div>`;
    },
    afterPage(container, jobId, {reset}) {
        bindItemJsonButtons(container);
        bindTabSearch(container, reset, {
            inputId: "#items-search",
            getValue: () => state.itemsSearch,
            setValue: (v) => {
                state.itemsSearch = v;
            },
            jobId,
            tab: "items",
        });
    },
};

async function renderItemsTab(container, jobId) {
    state.expandedItemNests.clear();
    container._itemsData = [];
    await loadInfinitePage(container, jobId, ITEMS_TAB, true);
}

function formatDurationMs(secs) {
    if (secs == null || secs === "") return null;
    const n = Number(secs);
    if (!Number.isFinite(n)) return null;
    return `${Math.round(n * 1000).toLocaleString()} ms`;
}

function requestFieldRow(label, valueHtml) {
    return `<tr class="item-root-row"><th scope="row">${esc(label)}</th><td class="item-root-val">${valueHtml}</td></tr>`;
}

function fieldsTableHtml(rowsHtml) {
    return `<table class="item-fields"><tbody>${rowsHtml}</tbody></table>`;
}

function detailPanelHtml(label, panelId, timeText, bodyHtml, extraClass = "") {
    const timePart = timeText ? `<time class="item-panel-time">${timeText}</time>` : "";
    const cls = extraClass ? `item-panel ${extraClass}` : "item-panel";
    return `<article class="${cls}"><header class="item-panel-head"><div class="item-panel-title"><span class="item-panel-label">${esc(label)}</span> <span class="item-panel-id">${esc(String(panelId))}</span>${timePart}</div></header>${bodyHtml}</article>`;
}

const overviewPh = (text = "—") => `<span class="item-placeholder">${esc(text)}</span>`;

const overviewArgTokens = (k, v) => {
    if (k === "start_urls" && Array.isArray(v)) return v.map((u) => esc(String(u)));
    if (Array.isArray(v)) return [`${esc(k)}=${v.map((x) => esc(String(x))).join(",")}`];
    if (v != null && typeof v === "object") return [`${esc(k)}=${esc(JSON.stringify(v))}`];
    return [`${esc(k)}=${esc(String(v))}`];
};

function overviewMetricLink(jobId, count, navKey) {
    const label = fmtNum(count);
    const nav = METRIC_NAV[navKey];
    return nav ? jobNavLink(jobId, label, nav, "overview-metric-link") : esc(label);
}

function overviewChartSeriesColors(canvas) {
    const panel = canvas?.closest?.(".overview-chart-panel") || document.documentElement;
    const style = getComputedStyle(panel);
    return {
        items: style.getPropertyValue("--chart-color-items").trim() || "#0ea5e9",
        requests: style.getPropertyValue("--chart-color-requests").trim() || "#6366f1",
        errors: style.getPropertyValue("--chart-color-errors").trim() || "#dc2626",
    };
}

const formatChartElapsed = (sec) => {
    // The two largest non-zero units, e.g. "1 m 5 s", "3 h 43 m", "2 d 31 s".
    let s = Math.max(0, Math.round(Number(sec) || 0));
    const parts = [];
    for (const [size, unit] of [[86400, "d"], [3600, "h"], [60, "m"], [1, "s"]]) {
        const n = Math.floor(s / size);
        if (n) parts.push(`${n} ${unit}`);
        s %= size;
    }
    return parts.slice(0, 2).join(" ") || "0 s";
};

/** Evenly spaced X-axis labels: as many as fit the chart width, up to 18 intervals. */
function overviewChartXTicks(duration, axisWidth) {
    const fit = Math.floor(axisWidth / 64);
    // Labels round to whole seconds, so very short jobs get one label per second at most.
    const intervals = Math.max(1, Math.min(18, fit, Math.floor(duration)));
    return Array.from({length: intervals + 1}, (_, i) => ({value: (duration * i) / intervals}));
}

function overviewChartTheme() {
    const root = getComputedStyle(document.documentElement);
    return {
        muted: root.getPropertyValue("--muted").trim() || "#94a3b8",
        border: root.getPropertyValue("--border").trim() || "#334155",
        text: root.getPropertyValue("--text-secondary").trim() || "#cbd5e1",
        tooltipBg: root.getPropertyValue("--surface-2").trim() || "#1e293b",
    };
}

function destroyOverviewChart(canvas) {
    if (!canvas) return;
    canvas.chart?.destroy();
    canvas.chart = null;
}

function mountOverviewActivityChart(canvas, data) {
    const points = data?.points;
    if (!canvas || !points?.length || typeof Chart === "undefined") return;
    const duration = Math.max(1, Number(data.duration_seconds) || points[points.length - 1]?.t || 1);
    const xy = (key) => points.map((p) => ({x: p.t || 0, y: p[key] || 0}));
    if (canvas.chart) {
        // Live refresh: swap the data in place so the hover and hidden series survive.
        canvas.chart.data.datasets.forEach((d) => (d.data = xy(d.key)));
        canvas.chart.options.scales.x.max = duration;
        canvas.chart.update("none");
        return;
    }
    const theme = overviewChartTheme();
    const colors = overviewChartSeriesColors(canvas);
    const series = (label, key, yAxisID) => ({
        label,
        key,
        data: xy(key),
        borderColor: colors[key],
        backgroundColor: colors[key],
        yAxisID,
        tension: 0.35,
        pointRadius: 0,
        pointHoverRadius: 4,
        borderWidth: 2,
    });
    canvas.chart = new Chart(canvas.getContext("2d"), {
        type: "line",
        data: {
            datasets: [
                series("Items", "items", "y1"),
                series("Requests", "requests", "y"),
                series("Errors", "errors", "yErrors"),
            ],
        },
        options: {
            maintainAspectRatio: false,
            interaction: {mode: "index", intersect: false},
            layout: {padding: {top: 6, right: 2, left: 2, bottom: 2}},
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        color: theme.text,
                        usePointStyle: true,
                        pointStyle: "line",
                        boxWidth: 28,
                        padding: 14,
                        font: {size: 11, weight: "600"},
                    },
                },
                tooltip: {
                    backgroundColor: theme.tooltipBg,
                    titleColor: theme.text,
                    bodyColor: theme.text,
                    borderColor: theme.border,
                    borderWidth: 1,
                    padding: 10,
                    callbacks: {
                        title: (items) => formatChartElapsed(items[0]?.parsed?.x),
                        label: (ctx) => `${ctx.dataset.label}: ${fmtNum(ctx.parsed.y)}`,
                    },
                },
            },
            scales: {
                x: {
                    type: "linear",
                    min: 0,
                    max: duration,
                    grid: {color: theme.border},
                    afterBuildTicks: (axis) => {
                        axis.ticks = overviewChartXTicks(axis.max, axis.width);
                    },
                    ticks: {
                        color: theme.muted,
                        maxRotation: 0,
                        autoSkip: false,
                        padding: 10,
                        font: {size: 11, weight: "500"},
                        callback: (v) => formatChartElapsed(v),
                    },
                },
                y: {
                    position: "left",
                    grid: {color: theme.border},
                    ticks: {color: theme.muted, padding: 4},
                    title: {
                        display: true,
                        text: "Requests",
                        color: theme.muted,
                        font: {size: 11, weight: "600"},
                    },
                },
                y1: {
                    position: "right",
                    grid: {drawOnChartArea: false},
                    ticks: {color: theme.muted, padding: 6, font: {size: 10}},
                    title: {
                        display: true,
                        text: "Items",
                        color: theme.muted,
                        font: {size: 11, weight: "600"},
                        padding: {top: 0, bottom: 6},
                    },
                },
                // Errors are tiny next to requests, so they get their own unlabelled
                // scale: the line shows when errors happened, the tooltip how many.
                yErrors: {display: false, min: 0, suggestedMax: 1},
            },
        },
    });
}

function jobActivityFallback(job) {
    const started = parseJobTime(job.started_at);
    const finished = parseJobTime(job.finished_at);
    let duration = Number(job.elapsed_seconds);
    if (!Number.isFinite(duration) || duration <= 0) {
        duration = started && finished ? Math.max(1, (finished - started) / 1000) : 1;
    }
    const requests = Number(job.requests_count) || 0;
    const items = Number(job.items_count) || 0;
    const errors = Number(job.errors_count) || 0;
    const steps = Math.min(48, Math.max(12, Math.max(requests, items, 4)));
    const points = [];
    for (let i = 0; i <= steps; i++) {
        const t = (duration * i) / steps;
        points.push({
            t,
            requests: Math.round((requests * i) / steps),
            items: Math.round((items * i) / steps),
            errors: Math.round((errors * i) / steps),
        });
    }
    return {duration_seconds: duration, points};
}

function overviewDetailRows(job) {
    const id = job.job_id || "";
    const spider = (job.spider_name || "").trim();
    const args = job.spider_args;
    const argKeys = args && typeof args === "object" ? Object.keys(args) : [];
    const argsHtml = argKeys.length
        ? `<span class="overview-args">${argKeys.flatMap((k) => overviewArgTokens(k, args[k])).join(", ")}</span>`
        : overviewPh("No arguments recorded");
    return [
        ["ID", `<span class="mono">${esc(id || "—")}</span>`],
        ["Outcome", outcomePill(job.finish_reason, job.status)],
        ["Spider", spider ? `<a href="#/?spider=${encodeURIComponent(spider)}" class="overview-spider-link">${esc(spider)}</a>` : overviewPh()],
        ["Arguments", argsHtml],
        ["Start time", fmtTime(job.started_at)],
        ["Finish time", fmtTime(job.finished_at)],
        ["Runtime", esc(fmtJobElapsed(job))],
        ["Scrape rate", esc(fmtJobRate(job))],
        ["Errors", overviewMetricLink(id, job.errors_count, "errors")],
        ["Items", overviewMetricLink(id, job.items_count, "items")],
        ["Log", overviewMetricLink(id, job.logs_count, "logs")],
        ["Requests", overviewMetricLink(id, job.requests_count, "requests")],
        ["Stats", overviewMetricLink(id, job.stats_count, "stats")],
    ].map(([label, html]) => requestFieldRow(label, html)).join("");
}

async function loadOverviewChart(canvas, job) {
    let activity = null;
    try {
        activity = await api(jobApiPath(job.job_id || "", "/activity"));
    } catch (_) {
        /* keep the current chart, or draw a straight line from the job totals */
    }
    if (!canvas.isConnected) return;
    if (activity?.points?.length) mountOverviewActivityChart(canvas, activity);
    else if (!canvas.chart) mountOverviewActivityChart(canvas, jobActivityFallback(job));
}

async function renderOverviewTab(body, job) {
    const table = `<table class="stats-table overview-details-table"><tbody>${overviewDetailRows(job)}</tbody></table>`;
    const details = `<article class="item-panel overview-panel"><header class="item-panel-head"><div class="item-panel-title"><span class="item-panel-label">Job details</span></div></header>${table}</article>`;
    const chart = `<article class="item-panel overview-chart-panel"><header class="item-panel-head"><div class="item-panel-title"><span class="item-panel-label">Activity</span></div></header><div class="overview-chart-box"><canvas class="overview-chart" role="img" aria-label="Cumulative items, requests and errors over time"></canvas></div></article>`;
    body.innerHTML = jobStaticTabHtml(`${chart}${details}`);
    const canvas = body.querySelector(".overview-chart");
    if (!canvas) return;
    if (job.status !== "running") canvas.dataset.status = job.status;
    await loadOverviewChart(canvas, job);
}

const OVERVIEW_CHART_REFRESH_MS = 5000;
let overviewChartTimer = null;

/** Live update of the Overview tab: details on every change, chart every few seconds. */
function patchOverviewLive(job) {
    const tbody = view.querySelector(".overview-details-table tbody");
    if (!tbody) return;
    tbody.innerHTML = overviewDetailRows(job);
    const canvas = view.querySelector(".overview-chart");
    // A finished job's chart is final; reload only while it runs or when its status changes.
    if (!canvas || canvas.dataset.status === job.status) return;
    if (job.status !== "running") canvas.dataset.status = job.status;
    // The timer fires after the latest update, so the chart also catches the job's last rows.
    overviewChartTimer ??= setTimeout(() => {
        overviewChartTimer = null;
        if (canvas.isConnected) loadOverviewChart(canvas, job);
    }, OVERVIEW_CHART_REFRESH_MS);
}

function formatStatValue(v) {
    if (v === null || v === undefined) return '<span class="item-placeholder">N/A</span>';
    if (typeof v === "boolean") return esc(String(v));
    if (typeof v === "number") return esc(Number.isInteger(v) ? v.toLocaleString() : String(v));
    if (typeof v === "object") return `<span class="mono">${esc(JSON.stringify(v))}</span>`;
    return formatItemValue(v);
}

function renderStatsTab(container, job) {
    const stats = job.stats;
    const keys = stats && typeof stats === "object" ? Object.keys(stats) : [];
    if (!keys.length || Number(job.stats_count) === 0) {
        container.innerHTML = `${tabToolbarSpacer()}<div class="items-list">${emptyState("📊", "No stats", "Scrapy crawl stats appear here when the job finishes or while stats are being collected.")}</div>`;
        return;
    }
    const rows = keys
        .sort((a, b) => a.localeCompare(b))
        .map((k) => requestFieldRow(k, formatStatValue(stats[k])))
        .join("");
    container.innerHTML = jobStaticTabHtml(
        `<article class="item-panel stats-panel"><header class="item-panel-head"><div class="item-panel-title"><span class="item-panel-label">Stats</span></div></header>${fieldsTableHtml(rows)}</article>`
    );
}

function requestFieldsTable(r) {
    const rows = [];
    const ms = formatDurationMs(r.response_time_secs);
    if (ms) rows.push(requestFieldRow("Duration", esc(ms)));
    if (r.fingerprint) {
        rows.push(requestFieldRow("Fingerprint", `<span class="mono">${esc(r.fingerprint)}</span>`));
    }
    rows.push(requestFieldRow("HTTP Method", esc(r.method || "GET")));
    if (r.parent_id != null && r.parent_id !== "") {
        rows.push(requestFieldRow("Parent Request #", `<button type="button" class="link-btn req-parent-link" data-parent-id="${esc(r.parent_id)}">${esc(r.parent_id)}</button>`));
    }
    if (r.response_size_bytes != null && r.response_size_bytes !== "") {
        rows.push(requestFieldRow("Response Size", esc(`${fmtNum(r.response_size_bytes)} bytes`)));
    }
    if (r.status_code != null && r.status_code !== "") {
        rows.push(requestFieldRow("HTTP Status", `<span class="status-code ${statusCodeClass(r.status_code)}">${esc(r.status_code)}</span>`));
    }
    if (r.url) rows.push(requestFieldRow("Url", formatItemValue(r.url)));
    return fieldsTableHtml(rows.join(""));
}

function requestPanelHtml(r, reqIndex) {
    return detailPanelHtml("Request", reqIndex, fmtTime(r.created_at), requestFieldsTable(r), "request-panel");
}

function bindRequestParentLinks(container, jobId) {
    container.querySelectorAll(".req-parent-link[data-parent-id]:not([data-parent-bound])").forEach((btn) => {
        btn.dataset.parentBound = "1";
        btn.addEventListener("click", () => {
            state.requestIdFilter = Number(btn.dataset.parentId);
            renderJob(jobId, "requests");
        });
    });
}

function requestsToolbarHtml() {
    const idFilterBar = state.requestIdFilter != null ? `<div class="req-id-filter"><span>Showing request #${esc(state.requestIdFilter)}</span><button type="button" class="btn btn-sm btn-ghost" id="req-clear-id">Show all requests</button></div>` : "";
    return tabToolbar(`${idFilterBar}${filterSelect("req-filter", "Filter requests", state.requestFilter, REQ_FILTER_OPTS)}`);
}

const REQUESTS_TAB = {
    key: "requests",
    pageSize: REQUESTS_PAGE_SIZE,
    loadingLabel: "requests",
    url(ctx, page) {
        const extra = {};
        if (state.requestFilter === "ok") extra.success = "true"; else if (state.requestFilter === "fail") extra.success = "false";
        if (state.requestIdFilter != null) extra.request_id = state.requestIdFilter;
        return `${jobApiPath(ctx)}/requests?${jobListQuery(page, REQUESTS_PAGE_SIZE, extra)}`;
    },
    renderChunk: (data, base) => data.items.map((r, i) => requestPanelHtml(r, base + i)).join(""),
    buildShell: (chunk, _data, footer) => `${requestsToolbarHtml()}${infiniteListBody("requests", chunk, ["🌐", "No requests", "Request logging may be disabled for this crawl."])}${footer}`,
    afterPage(container, jobId, {reset}) {
        bindOnReset(container, reset, [["#req-filter", "change", async (e) => {
            state.requestFilter = e.target.value;
            state.jobPage.requests = 1;
            syncJobHashQuiet(jobId, "requests");
            await reloadJobListTab("requests", jobId);
        }], ["#req-clear-id", "click", async () => {
            state.requestIdFilter = null;
            state.jobPage.requests = 1;
            syncJobHashQuiet(jobId, "requests");
            await reloadJobListTab("requests", jobId);
        }],]);
        bindRequestParentLinks(container, jobId);
    },
};

const renderRequestsTab = (container, jobId) => loadInfinitePage(container, jobId, REQUESTS_TAB, true);

const logLineText = (log) => {
    const head = log.logger ? `[${log.logger}] ${log.message ?? ""}` : (log.message ?? "");
    return (log.exception ? `${head}\n${log.exception}` : head).trim();
};

const formatLogText = (text) => esc(text).replace(/(https?:\/\/[^\s<]+)/g, '<a class="log-url" href="$1" target="_blank" rel="noopener">$1</a>');

const LOG_PREVIEW = 220;

/** Cut index for preview: prefer end of sentence, else end of word — never mid-word at maxLen. */
const logPreviewCutIndex = (head, maxLen) => {
    if (head.length <= maxLen) return head.length;
    const minCut = Math.floor(maxLen * 0.55);
    let sentenceEnd = -1;
    for (const m of head.slice(0, maxLen).matchAll(/[.!?](?:\s+|$)/g)) {
        const end = m.index + m[0].length;
        if (end >= minCut) sentenceEnd = end;
    }
    if (sentenceEnd > 0) return sentenceEnd;

    let cut = maxLen;
    while (cut > minCut && head[cut - 1] !== " " && head[cut - 1] !== "\t") cut--;
    if (cut > minCut) {
        while (cut > 0 && /\s/.test(head[cut - 1])) cut--;
        return cut;
    }

    cut = maxLen;
    while (cut < head.length && head[cut] !== " " && head[cut] !== "\t") cut++;
    return cut;
};

const logExpandParts = (text) => {
    const i = text.indexOf("\n");
    const head = i < 0 ? text : text.slice(0, i);
    const tail = i < 0 ? "" : text.slice(i + 1);
    const cut = logPreviewCutIndex(head, LOG_PREVIEW);
    const over = cut < head.length;
    let extra = over ? head.slice(cut).trimStart() : tail;
    if (over && tail) extra = `${extra}\n${tail}`;
    if (!extra.trim()) return null;
    return {
        preview: over ? `${head.slice(0, cut).trimEnd()}…` : head, extra,
    };
};

const logMsgHtml = (text) => {
    const p = logExpandParts(text);
    const head = formatLogText(p ? p.preview : text);
    if (!p) return `<div class="log-msg">${head}</div>`;
    return `<div class="log-msg log-msg--expandable"><div class="log-msg-head">${head} <button type="button" class="link-btn log-more">More</button></div><pre class="log-msg-full" hidden>${formatLogText(p.extra)}</pre></div>`;
};

const logRowHtml = (log, idx) => {
    const lv = String(log.level || "INFO").toUpperCase();
    const rowLv = lv === "CRITICAL" ? "critical" : lv.toLowerCase();
    return `<tr class="log-row log-row--${rowLv}"><td class="log-idx" data-label="#"><span class="log-idx-num">${idx}</span></td><td class="log-time" data-label="Time">${fmtTime(log.time)}</td><td data-label="Level"><span class="log-level level-${esc(lv)}">${esc(lv)}</span></td><td class="log-msg-cell" data-label="Message">${logMsgHtml(logLineText(log))}</td></tr>`;
};

const logsToolbar = () =>
    tabToolbar(
        `${tabSearchField("logs-search", "Search logs", state.logsSearch, "Search…", {wide: true})}${filterSelect("log-level", "Filter log level", state.logLevel, LOG_LEVEL_OPTS)}`,
    );

const LOGS_TAB = {
    key: "logs",
    pageSize: LOGS_PAGE_SIZE,
    loadingLabel: "logs",
    url: (ctx, page) =>
        `${jobApiPath(ctx)}/logs?${jobListQuery(page, LOGS_PAGE_SIZE, {
            level: state.logLevel || null,
            q: state.logsSearch || null,
        })}`,
    renderChunk: (data, base) => data.items.map((log, i) => logRowHtml(log, base + i)).join(""),
    listHostHtml(chunk, data, footer) {
        const filtered = Boolean(state.logsSearch || state.logLevel);
        if (!data.items.length && !chunk) {
            const empty = filtered
                ? ["📋", "No matching logs", "Try another search term or log level."]
                : ["📋", "No logs", "No log lines were stored for this job."];
            return emptyState(...empty);
        }
        const panelBody = `<table class="logs-table"><thead><tr><th class="log-idx">#</th><th>Time</th><th>Level</th><th>Message</th></tr></thead><tbody data-infinite-list="logs">${chunk}</tbody></table>`;
        const panel = `<article class="item-panel logs-panel"><header class="item-panel-head"><div class="item-panel-title"><span class="item-panel-label">Logs</span></div></header>${panelBody}</article>`;
        return `<div class="items-list">${panel}</div>${footer}`;
    },
    buildShell(chunk, data, footer) {
        return `${logsToolbar()}<div class="tab-list-host" data-tab-list-host>${LOGS_TAB.listHostHtml(chunk, data, footer)}</div>`;
    },
    afterPage: (container, jobId, {reset}) => {
        bindOnReset(container, reset, [
            [
                "#log-level",
                "change",
                async (e) => {
                    state.logLevel = e.target.value;
                    state.jobPage.logs = 1;
                    syncJobHashQuiet(jobId, "logs");
                    await reloadJobListTab("logs", jobId);
                },
            ],
        ]);
        bindTabSearch(container, reset, {
            inputId: "#logs-search",
            getValue: () => state.logsSearch,
            setValue: (v) => {
                state.logsSearch = v;
            },
            jobId,
            tab: "logs",
        });
    },
};

const renderLogsTab = (container, jobId) => loadInfinitePage(container, jobId, LOGS_TAB, true);

const JOB_LIST_TABS = {items: ITEMS_TAB, logs: LOGS_TAB, requests: REQUESTS_TAB};

function syncTabSearchInputs(tab) {
    if (tab === "logs") {
        const el = view.querySelector("#logs-search");
        if (el) el.value = state.logsSearch;
        const lv = view.querySelector("#log-level");
        if (lv) lv.value = state.logLevel;
    } else if (tab === "items") {
        const el = view.querySelector("#items-search");
        if (el) el.value = state.itemsSearch;
    }
}

async function reloadJobListHost(container, jobId, cfg) {
    const host = container.querySelector("[data-tab-list-host]");
    if (!host || typeof cfg.listHostHtml !== "function") {
        await loadInfinitePage(container, jobId, cfg, true);
        return;
    }
    const {key, url, loadingLabel, renderChunk, listHostHtml, pageSize, afterPage} = cfg;
    const loadId = ++infiniteLoadSeq;
    teardownInfiniteScroll();
    container.dataset[`${key}Page`] = "0";
    container.dataset[`${key}Done`] = "";
    state.jobPage[key] = 1;
    if (key === "items") {
        state.expandedItemNests.clear();
        delete container._itemsData;
    }
    host.innerHTML = `<div class="empty">Loading ${loadingLabel}…</div>`;
    setInfiniteLoading(container, true);
    let data;
    try {
        data = await api(url(jobId, 1));
    } catch (err) {
        if (loadId !== infiniteLoadSeq) return;
        host.innerHTML = `<div class="error-banner">${esc(err.message)}</div>`;
        setInfiniteLoading(container, false);
        return;
    }
    if (loadId !== infiniteLoadSeq) return;
    const chunk = renderChunk(data, 0, container);
    const pageSz = data.page_size || pageSize;
    const done = data.page >= data.pages;
    const footer = data.total && !done ? infiniteFooter(data.items.length, data.total) : "";
    host.innerHTML = listHostHtml(chunk, data, footer);
    if (key === "items") syncExpandedItemNests(container, "restore");
    container.dataset[`${key}Page`] = "1";
    container.dataset[`${key}Done`] = done ? "1" : "";
    afterPage?.(container, jobId, {reset: false, data});
    setInfiniteLoading(container, false);
    setupInfiniteScroll(container, !done, () => loadInfinitePage(container, jobId, cfg, false));
}

async function reloadJobListTab(tab, jobId) {
    const body = view.querySelector("#tab-body");
    const cfg = JOB_LIST_TABS[tab];
    if (!body || !cfg) {
        await renderJob(jobId, tab);
        return;
    }
    if ((tab === "items" || tab === "logs") && body.querySelector("[data-tab-list-host]")) {
        await reloadJobListHost(body, jobId, cfg);
        return;
    }
    teardownInfiniteScroll();
    if (tab === "items") {
        state.expandedItemNests.clear();
        delete body._itemsData;
    }
    state.jobPage[tab] = 1;
    await loadInfinitePage(body, jobId, cfg, true);
}

async function render() {
    const route = parseRoute();
    await loadHealth();
    if (route.name === "job") {
        state.requestFilter = route.req;
        state.logLevel = route.logLevel;
        if (route.tab === "items") state.itemsSearch = route.searchQ;
        if (route.tab === "logs") state.logsSearch = route.searchQ;
        const sameShell =
            state.currentJobId === route.jobId &&
            state.currentJobTab === route.tab &&
            JOB_LIST_TABS[route.tab] &&
            view.querySelector("#tab-body");
        if (sameShell) {
            syncTabSearchInputs(route.tab);
            await reloadJobListTab(route.tab, route.jobId);
            syncLive();
            return;
        }
        await renderJob(route.jobId, route.tab);
        return;
    }
    state.jobsFilter.spider = route.spider;
    state.jobsFilter.status = route.status;
    state.jobsPage = 1;
    await renderJobs();
}

const syncScrollTopBtn = () => {
    if (scrollTopBtn) scrollTopBtn.hidden = window.scrollY < SCROLL_TOP_AT;
};

scrollTopBtn?.addEventListener("click", () => window.scrollTo({top: 0, behavior: "smooth"}));
window.addEventListener("scroll", syncScrollTopBtn, {passive: true});
document.addEventListener("visibilitychange", () => syncLive());
window.addEventListener("hashchange", render);
syncScrollTopBtn();
render();
