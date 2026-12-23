//! Remote membership lookups share a cache on the native user, scoped to its SDK.
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, OnceLock, Weak};
use std::time::{Duration, Instant};

use arc_swap::{ArcSwap, ArcSwapOption, RefCnt};
use parking_lot::{Condvar, Mutex};

use crate::id_lists_adapter::IdListManifest;
use crate::id_lists_adapter::membership_client::{
    MembershipAnswer, lookup_membership, membership_url,
};
use crate::networking::NetworkClient;
use crate::observability::ops_stats::OpsStatsForInstance;
use crate::statsig_runtime::StatsigRuntime;
use crate::user::StatsigUserInternal;
use crate::user::fast_statsig_user::FastStatsigUser;
use crate::user::statsig_user_internal::InternalUserRef;
use crate::{Statsig, StatsigOptions};

use super::remote_id_list_metrics::{RemoteIdListMetrics, rpc_result_label};
pub(crate) use super::remote_id_list_revisions::{ObservedList, RemoteListIdentity};
use crate::user::unit_id::{USER_ID_TYPE, is_user_id_type};

/// The primary unit has a reserved canonical key. Custom keys preserve case.
fn canonical_id_type(id_type: &str) -> &str {
    if is_user_id_type(id_type) {
        USER_ID_TYPE
    } else {
        id_type
    }
}

const SERVE_WAIT: Duration = Duration::from_millis(100);

impl StatsigUserInternal<'_, '_> {
    /// Share one membership wait budget across the evaluations in this call.
    #[doc(hidden)]
    #[must_use]
    pub fn with_membership_deadline(mut self, sdk: &Statsig) -> Self {
        if sdk.remote_id_list_resolver.is_some() {
            self.membership_deadline
                .get_or_insert_with(|| Instant::now() + SERVE_WAIT);
        }
        self
    }
}

type MembershipWait = fn(&mut (dyn FnMut() + Send));

pub(crate) struct RemoteIdListResolver {
    endpoint: Option<String>,
    network: Arc<NetworkClient>,
    closed: AtomicBool,
    pub(super) revisions: super::remote_id_list_revisions::RemoteIdListRevisions,
    revision_deadline: Mutex<Option<tokio::time::Instant>>,
    wait_with_binding: OnceLock<MembershipWait>,
    metrics: RemoteIdListMetrics,
    runtime: Weak<StatsigRuntime>,
    io_id: OnceLock<tokio::runtime::Id>,
}

impl RemoteIdListResolver {
    pub(super) fn new(
        sdk_key: &str,
        options: &StatsigOptions,
        ops: &Arc<OpsStatsForInstance>,
        runtime: &Arc<StatsigRuntime>,
        network: Arc<NetworkClient>,
    ) -> Self {
        // Remote files stay off the worker even if the endpoint is unavailable.
        let url = options
            .id_lists_url
            .as_deref()
            .filter(|_| options.disable_network != Some(true));
        Self {
            endpoint: membership_url(sdk_key, url).map(Into::into),
            network,
            closed: AtomicBool::new(false),
            revisions: Default::default(),
            revision_deadline: Mutex::new(None),
            wait_with_binding: OnceLock::new(),
            metrics: RemoteIdListMetrics::new(options, ops),
            runtime: Arc::downgrade(runtime),
            io_id: OnceLock::new(),
        }
    }

    fn is_closed(&self) -> bool {
        self.closed.load(Ordering::Acquire)
    }

    pub(super) fn session(self: &Arc<Self>, deadline: Option<Instant>) -> RemoteIdListSession<'_> {
        RemoteIdListSession {
            client: self,
            deadline,
            cache: OnceLock::new(),
            unconfirmed: Vec::new(),
            async_wait: false,
        }
    }

    pub(crate) fn observe_manifest_poll(
        &self,
        manifest: Option<&IdListManifest>,
        max_age: Option<Duration>,
    ) {
        if let Some(max_age) = max_age {
            let now = tokio::time::Instant::now();
            let mut deadline = self.revision_deadline.lock();
            if manifest.is_some() {
                *deadline = Some(now + max_age);
            } else if deadline.take_if(|expires| now > *expires).is_some() {
                self.revisions.expire();
            }
        }
        if let Some(manifest) = manifest {
            self.revisions.update(manifest);
        }
    }

    pub(crate) async fn prepare_runtime(&self, manifest: &IdListManifest) {
        if self.io_id.get().is_none()
            && self.endpoint.is_some()
            && manifest.values().any(|row| row.is_remote())
        {
            let Some(runtime) = self.runtime.upgrade() else {
                return;
            };
            if let Some(id) = runtime.try_prepare_owned_runtime(SERVE_WAIT).await {
                let _ = self.io_id.set(id);
            }
        }
    }

    pub(super) fn shutdown(&self) {
        self.closed.store(true, Ordering::Release);
    }
}

enum CachedLookup {
    Ready(bool),
    Pending {
        entry: Arc<MembershipCacheEntry>,
        start: bool,
    },
}

#[derive(Clone, Copy)]
struct CompletedMembership {
    is_member: bool,
    reusable: bool,
    completed_at: Instant,
}

/// Replacing the entry for a changed identity or manifest revision leaves
/// in-flight requests and their waiters attached to their original entry.
struct MembershipCacheEntry {
    list: String,
    id_type: String,
    id: String,
    observed_list: Option<Arc<RemoteListIdentity>>,
    answer: OnceLock<Option<CompletedMembership>>,
    wait_lock: Mutex<()>,
    completed: Condvar,
    async_completed: tokio::sync::Notify,
}

/// Membership observations retained across hydration attempts within one getter.
#[derive(Default)]
pub(crate) struct RemoteIdListAnswers {
    // Prepared users (and users shared by live SDKs) can have an evaluation-local
    // cache. Carry it forward so confirmed replies survive hydration too.
    cache: Option<Arc<RemoteIdListCache>>,
    entries: Vec<(Arc<MembershipCacheEntry>, Option<bool>)>,
    deadline: Option<Instant>,
}

/// All conditions in one evaluation share its requests and answers.
pub(crate) struct RemoteIdListSession<'a> {
    client: &'a Arc<RemoteIdListResolver>,
    deadline: Option<Instant>,
    cache: OnceLock<Arc<RemoteIdListCache>>,
    // Only a pending or uncorroborated reply needs evaluation-local retention.
    unconfirmed: Vec<(Arc<MembershipCacheEntry>, Option<bool>)>,
    async_wait: bool,
}

impl RemoteIdListSession<'_> {
    pub(crate) fn enable_async_wait(&mut self) {
        self.async_wait = true;
        // Lazy config downloads can precede the first membership lookup. Start
        // this evaluation's membership budget at that lookup, not at FFI entry.
        self.deadline = None;
    }

    pub(crate) fn restore_answers(&mut self, mut answers: RemoteIdListAnswers) {
        if let Some(cache) = answers.cache.take() {
            let _ = self.cache.set(cache);
        }
        answers
            .entries
            .retain(|(entry, _)| match self.client.revisions.get(&entry.list) {
                // An unversioned answer belongs to this list's lifetime too,
                // not to a new list that later appears under the same name.
                Some(ObservedList::Remote(current)) => entry.matches_list_identity(Some(&current)),
                _ => false,
            });
        // A timeout is an observation too. A late reply may warm another getter,
        // but must not change this getter after a config hydration retry.
        self.unconfirmed = answers.entries;
        self.deadline = answers.deadline.or(self.deadline);
    }

    pub(crate) fn into_answers(self) -> RemoteIdListAnswers {
        RemoteIdListAnswers {
            cache: self.cache.into_inner(),
            entries: self.unconfirmed,
            deadline: self.deadline,
        }
    }

    pub(crate) fn has_pending(&self) -> bool {
        let Some(deadline) = self.deadline else {
            return false;
        };
        self.unconfirmed.iter().any(|(entry, answer)| {
            answer.is_none()
                && match entry.answer.get() {
                    None => Instant::now() < deadline,
                    Some(Some(reply)) => reply.completed_at <= deadline,
                    Some(None) => false,
                }
        })
    }

    pub(crate) async fn resolve_pending(&mut self) {
        let Some(deadline) = self.deadline else {
            return;
        };
        for (entry, answer) in &mut self.unconfirmed {
            if answer.is_some() {
                continue;
            }
            let notified = entry.async_completed.notified();
            tokio::pin!(notified);
            notified.as_mut().enable();
            if entry.answer.get().is_none() {
                let _ = tokio::time::timeout_at(deadline.into(), notified).await;
            }
            if let Some(Some(reply)) = entry.answer.get() {
                if reply.completed_at <= deadline {
                    // Keep uncacheable answers too: they are authoritative for
                    // this evaluation even when the next call must fetch again.
                    *answer = Some(reply.is_member);
                }
            }
        }
    }

    fn cache_for(&self, user: &StatsigUserInternal<'_, '_>) -> &Arc<RemoteIdListCache> {
        self.cache
            .get_or_init(|| RemoteIdListCache::for_user(user, self.client))
    }

    pub(crate) fn observed(&self, name: &str) -> Option<ObservedList> {
        self.client.revisions.get(name)
    }

    pub(crate) fn lookup(
        &mut self,
        user: &StatsigUserInternal<'_, '_>,
        list: &str,
        id_type: &str,
        id: &str,
        identity: Option<&Arc<RemoteListIdentity>>,
    ) -> Option<bool> {
        let client = self.client;
        if id.is_empty()
            || id_type.trim().is_empty()
            || client.is_closed()
            || client.endpoint.is_none()
        {
            client.metrics.record(list, "unavailable");
            return None;
        }
        let id_type = canonical_id_type(id_type);
        // Keep a single answer within an evaluation, even when it cannot be cached.
        if let Some((_, answer)) = self.unconfirmed.iter().find(|(e, _)| {
            e.list == list
                && e.id_type == id_type
                && e.id == id
                && e.matches_list_identity(identity)
        }) {
            return *answer;
        }
        let (entry, start) = match self.cache_for(user).entry_for(identity, list, id_type, id) {
            CachedLookup::Ready(member) => {
                client.metrics.record(list, "cache_hit");
                return Some(member);
            }
            CachedLookup::Pending { entry, start } => (entry, start),
        };
        client.metrics.record(list, "cache_miss");
        let deadline = *self
            .deadline
            .get_or_insert_with(|| Instant::now() + SERVE_WAIT);
        let answer = self.start_and_wait(&entry, start, deadline);
        let ready = answer
            .flatten()
            .filter(|reply| reply.completed_at <= deadline);
        client.metrics.record(
            list,
            if ready.is_some() {
                "answered"
            } else if answer.is_none() {
                "pending"
            } else {
                "unavailable"
            },
        );
        let result = ready.map(|reply| reply.is_member);
        if !ready.is_some_and(|reply| reply.reusable) {
            self.unconfirmed.push((entry, result));
        }
        result
    }

    fn start_and_wait(
        &self,
        entry: &Arc<MembershipCacheEntry>,
        start: bool,
        deadline: Instant,
    ) -> Option<Option<CompletedMembership>> {
        let current = tokio::runtime::Handle::try_current()
            .ok()
            .map(|handle| handle.id());
        // Never wait on the reactor that must submit and complete this request.
        let (lock_deadline, deadline) = match (current, self.client.io_id.get()) {
            _ if self.async_wait => {
                let now = Instant::now();
                (now, now)
            }
            (Some(id), Some(io)) if id == *io => {
                let now = Instant::now();
                (now, now)
            }
            (Some(_), None) => (Instant::now(), deadline),
            _ => (deadline, deadline),
        };
        let client = self.client;
        let mut answer = None;
        let mut lookup = || {
            // Re-read the live handle after a process reset or fork.
            let io = StatsigRuntime::try_get_owned_runtime_handle(lock_deadline);
            let wait_deadline = match &io {
                Some(io) if Some(io.id()) != current => deadline,
                _ => Instant::now(),
            };
            if start {
                entry.start(client, io.as_ref(), wait_deadline);
            }
            if entry.answer.get().is_none() && wait_deadline > Instant::now() {
                entry.wait_until(wait_deadline);
            }
            answer = entry.answer.get().copied();
        };
        match client.wait_with_binding.get() {
            Some(wait_with_binding) if deadline > Instant::now() => wait_with_binding(&mut lookup),
            _ => lookup(),
        }
        answer
    }
}

/// A user may share this slot with its clones before any SDK has claimed it.
pub(crate) type SharedMembershipCache = Arc<ArcSwapOption<RemoteIdListCache>>;

type EntriesByUnit = Arc<Vec<Arc<MembershipCacheEntry>>>;

pub(crate) struct RemoteIdListCache {
    owner: Weak<RemoteIdListResolver>,
    lists: ArcSwap<HashMap<String, EntriesByUnit>>,
}

impl RemoteIdListCache {
    fn for_user(
        user: &StatsigUserInternal<'_, '_>,
        client: &Arc<RemoteIdListResolver>,
    ) -> Arc<Self> {
        let memberships = match user.user_ref {
            InternalUserRef::Fast(user) => &user.memberships,
            InternalUserRef::Public(user) => &user.memberships,
            // Prepared overlays share metadata across identities.
            InternalUserRef::Prepared(_) => return Arc::new(Self::new(client)),
        };
        let slot =
            memberships.get_or_init(|| Arc::new(ArcSwapOption::from_pointee(Self::new(client))));
        loop {
            let current = slot.load();
            if let Some(cache) = current.as_ref() {
                if cache.owner.as_ptr() == Arc::as_ptr(client) {
                    return Arc::clone(cache);
                }
                // A second live SDK gets its own cache for this evaluation.
                if cache.owner.upgrade().is_some_and(|sdk| !sdk.is_closed()) {
                    return Arc::new(Self::new(client));
                }
            }
            let replacement = Arc::new(Self::new(client));
            let previous = slot.compare_and_swap(&current, Some(Arc::clone(&replacement)));
            if RefCnt::as_ptr(&*current) == RefCnt::as_ptr(&*previous) {
                return replacement;
            }
        }
    }

    fn new(client: &Arc<RemoteIdListResolver>) -> Self {
        Self {
            owner: Arc::downgrade(client),
            lists: ArcSwap::default(),
        }
    }

    fn entry_for(
        &self,
        observed_list: Option<&Arc<RemoteListIdentity>>,
        list: &str,
        id_type: &str,
        id: &str,
    ) -> CachedLookup {
        loop {
            let lists = self.lists.load();
            if let Some(lookup) = lists
                .get(list)
                .and_then(|entries| entries.iter().find(|entry| entry.id_type == id_type))
                .filter(|entry| entry.id == id && entry.matches_list_identity(observed_list))
                .and_then(|entry| entry.cached_lookup())
            {
                return lookup;
            }
            let entry = Arc::new(MembershipCacheEntry {
                list: list.into(),
                id_type: id_type.into(),
                id: id.into(),
                observed_list: observed_list.cloned(),
                answer: OnceLock::new(),
                wait_lock: Mutex::default(),
                completed: Condvar::new(),
                async_completed: tokio::sync::Notify::new(),
            });
            // The writer that publishes the pending entry owns starting its request.
            let mut next = (**lists).clone();
            let entries = Arc::make_mut(next.entry(list.into()).or_default());
            entries.retain(|other| {
                other.id_type != id_type && other.matches_list_identity(observed_list)
            });
            entries.push(entry.clone());
            if Arc::ptr_eq(&lists, &self.lists.compare_and_swap(&lists, Arc::new(next))) {
                return CachedLookup::Pending { entry, start: true };
            }
        }
    }
}

impl MembershipCacheEntry {
    fn matches_list_identity(&self, current: Option<&Arc<RemoteListIdentity>>) -> bool {
        self.observed_list.as_ref().map(Arc::as_ptr) == current.map(Arc::as_ptr)
    }

    fn cached_lookup(self: &Arc<Self>) -> Option<CachedLookup> {
        match self.answer.get() {
            Some(Some(answer)) if answer.reusable => Some(CachedLookup::Ready(answer.is_member)),
            None => Some(CachedLookup::Pending {
                entry: self.clone(),
                start: false,
            }),
            Some(_) => None,
        }
    }

    fn wait_until(&self, deadline: Instant) {
        if let Some(mut guard) = self.wait_lock.try_lock_until(deadline) {
            self.completed
                .wait_while_until(&mut guard, |_| self.answer.get().is_none(), deadline);
        }
    }

    fn start(
        self: &Arc<Self>,
        client: &Arc<RemoteIdListResolver>,
        io: Option<&tokio::runtime::Handle>,
        deadline: Instant,
    ) {
        // Wake waiters on cancellation or spawn failure, including SDK shutdown.
        let client = client.clone();
        let task = scopeguard::guard(self.clone(), |entry| entry.finish(None));
        let Some(runtime) = client.runtime.upgrade() else {
            return;
        };
        let Some(io) = io else {
            return;
        };
        runtime.try_spawn_on(io, deadline, "id_list_membership_lookup", async move {
            let (false, Some(endpoint)) = (client.is_closed(), client.endpoint.as_deref()) else {
                return;
            };
            let rpc_start = client.metrics.rpc_start();
            let result = lookup_membership(
                &client.network,
                endpoint,
                &task.list,
                &task.id_type,
                &task.id,
            )
            .await;
            let elapsed = rpc_start.map(|start| start.elapsed());
            let outcome = rpc_result_label(&result);
            let entry = scopeguard::ScopeGuard::into_inner(task);
            entry.finish(result.ok().flatten());
            client
                .metrics
                .record_rpc_latency(&entry.list, elapsed, outcome);
        });
    }

    fn finish(&self, response: Option<MembershipAnswer>) {
        // Serve any answer. A matching revision lets later calls reuse it.
        let answer = response.map(|response| CompletedMembership {
            is_member: response.is_member,
            completed_at: Instant::now(),
            reusable: response.revision.is_some()
                && response.revision.as_ref()
                    == self
                        .observed_list
                        .as_ref()
                        .and_then(|list| list.revision.as_ref()),
        });
        let guard = self.wait_lock.lock();
        if self.answer.set(answer).is_err() {
            return;
        }
        drop(guard);
        self.completed.notify_all();
        self.async_completed.notify_waiters();
    }
}

impl Statsig {
    pub(crate) fn remote_id_list_session(
        &self,
        deadline: Option<Instant>,
    ) -> Option<RemoteIdListSession<'_>> {
        self.remote_id_list_resolver
            .as_ref()
            .map(|resolver| resolver.session(deadline))
    }

    /// Whether binding evaluations can encounter a remote membership wait.
    #[doc(hidden)]
    pub fn has_remote_id_list_resolver(&self) -> bool {
        self.remote_id_list_resolver.is_some()
    }

    /// Install one binding hook for cold I/O waits. Rust selects the enabled
    /// resolvers; bindings do not need to know which features perform I/O.
    #[doc(hidden)]
    pub fn set_io_wait(&self, wait: fn(&mut (dyn FnMut() + Send))) {
        self.set_remote_id_list_wait(wait);
        self.spec_store.set_lazy_dynamic_config_wait(wait);
    }

    /// Let a binding release its runtime lock while a remote answer is pending.
    /// Set at binding construction. Only an opted-in resolver uses the callback.
    #[doc(hidden)]
    pub fn set_remote_id_list_wait(&self, wait: fn(&mut (dyn FnMut() + Send))) {
        if let Some(resolver) = &self.remote_id_list_resolver {
            let _ = resolver.wait_with_binding.set(wait);
        }
    }

    /// Preserve a standard user's membership slot before an async binding owns its clone.
    #[doc(hidden)]
    pub fn clone_statsig_user_for_evaluation(
        &self,
        user: &crate::StatsigUser,
    ) -> crate::StatsigUser {
        if self.remote_id_list_resolver.is_some() {
            user.memberships.get_or_init(Default::default);
        }
        user.clone()
    }

    /// Share membership lookups between a binding's original user and its evaluation clone.
    #[doc(hidden)]
    pub fn clone_user_for_evaluation(&self, user: &FastStatsigUser) -> FastStatsigUser {
        if self.remote_id_list_resolver.is_some() {
            user.memberships.get_or_init(Default::default);
        }
        user.clone()
    }
}

#[cfg(test)]
#[path = "__tests__/remote_id_lists_tests.rs"]
mod tests;

#[cfg(all(test, feature = "reqwest", not(feature = "custom_network_provider")))]
#[path = "__tests__/remote_id_list_hydration_tests.rs"]
mod hydration_tests;
