use std::{
    borrow::{Borrow, Cow},
    cell::{Cell, LazyCell},
    sync::Arc,
};

use crate::spec_store::lazy_dynamic_configs::DeferredConfig;
use crate::specs_response::dynamic_config_load_mode::DynamicConfigLoadMode;
use crate::specs_response::parse_options::should_defer_lazy_dynamic_configs;
use ahash::{HashMap, HashMapExt};
use rkyv::{primitive::ArchivedU64, vec::ArchivedVec};
use serde::{
    Deserialize, Deserializer, Serialize, Serializer,
    de::{Error as SerdeError, MapAccess, Visitor},
    ser::{SerializeSeq, SerializeStruct},
};
use serde_json::value::RawValue;

use crate::{
    evaluation::evaluation_data::SpecView,
    interned_string::InternedString,
    interned_values::{
        InternedStore,
        interned_store::MmapProjectId,
        mmap_data_v2::{
            ArchivedMmapDynamicString, ArchivedMmapReturnable, ArchivedMmapRule, MmapSpecHandle,
        },
        mmap_data_v3::ArchivedDirectSpec,
    },
    log_e,
    specs_response::{
        explicit_params::ExplicitParameters,
        parse_options::{
            should_preserve_session_update_mode, should_skip_unhydrated_dynamic_configs_for_preload,
        },
        spec_types::Spec,
    },
};

const TAG: &str = "SpecsHashMap";
// Keys inside authored parameter and return values are user data. Only entity/rule
// declarations directly inside these maps participate in the remote-value contract.
pub(crate) const INLINE_ONLY_ENTITY_MAPS: &[&str] = &[
    "feature_gates",
    "layer_configs",
    "param_stores",
    "condition_map",
    "override_rules",
];

const REMOTE_CONFIG_METADATA_JSON_KEY: &str = "remoteConfigMetadata";
const UNHYDRATED_JSON_REMOTE_CONFIG_METADATA_MESSAGE: &str =
    "Remote config metadata reached the JSON decoder before hydration";

type RawJsonObject<'a> = HashMap<String, &'a RawValue>;

pub(crate) fn raw_spec_has_unhydrated_remote_config_metadata(json_string: &str) -> bool {
    // The producer emits the literal key, while the unicode-escape fallback
    // keeps manually supplied bootstrap JSON from bypassing this guard.
    if !may_mention_remote_metadata(json_string.as_bytes()) {
        return false;
    }

    // Decode only producer-owned object structure. Values stay raw so a valid
    // return-value number lexeme that serde_json::Value cannot represent does
    // not make this guard incorrectly conclude that metadata is absent.
    let Ok(spec) = serde_json::from_str::<RawJsonObject<'_>>(json_string) else {
        return false;
    };
    spec.contains_key(REMOTE_CONFIG_METADATA_JSON_KEY)
        || spec
            .get("rules")
            .is_some_and(|rules| raw_rules_have_remote_metadata(rules))
}

pub(super) fn raw_rules_have_remote_metadata(rules: &RawValue) -> bool {
    let Ok(rules) = serde_json::from_str::<Vec<&RawValue>>(rules.get()) else {
        return false;
    };
    rules.iter().any(|rule| {
        serde_json::from_str::<RawJsonObject<'_>>(rule.get())
            .is_ok_and(|fields| fields.contains_key(REMOTE_CONFIG_METADATA_JSON_KEY))
    })
}

pub(crate) fn raw_map_has_unhydrated_remote_config_metadata(raw: &str) -> serde_json::Result<bool> {
    if !may_mention_remote_metadata(raw.as_bytes()) || !raw.trim_start().starts_with('{') {
        return Ok(false);
    }
    struct CheckEntries;

    impl<'de> Visitor<'de> for CheckEntries {
        type Value = bool;

        fn expecting(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
            formatter.write_str("an entity map")
        }

        fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<bool, A::Error> {
            // A later duplicate replaces the entire entry. Retain only the names
            // that currently declare metadata, never a copy of their specs.
            let mut forbidden = std::collections::HashSet::new();
            while let Some((name, spec)) = map.next_entry::<String, &RawValue>()? {
                if raw_spec_has_unhydrated_remote_config_metadata(spec.get()) {
                    forbidden.insert(name);
                } else {
                    forbidden.remove(&name);
                }
            }
            Ok(!forbidden.is_empty())
        }
    }

    serde_json::Deserializer::from_str(raw).deserialize_map(CheckEntries)
}

pub(crate) fn may_mention_remote_metadata(bytes: &[u8]) -> bool {
    memchr::memmem::find(bytes, REMOTE_CONFIG_METADATA_JSON_KEY.as_bytes()).is_some()
        || memchr::memmem::find(bytes, br"\u").is_some()
}

pub(crate) fn json_maps_have_remote_metadata<'a>(
    bytes: &[u8],
    keys: impl IntoIterator<Item = &'a str>,
) -> bool {
    if !may_mention_remote_metadata(bytes) {
        return false;
    }
    let Ok(payload) = serde_json::from_slice::<RawJsonObject<'_>>(bytes) else {
        return false;
    };
    keys.into_iter().any(|key| {
        payload.get(key).is_some_and(|map| {
            raw_map_has_unhydrated_remote_config_metadata(map.get()).unwrap_or(false)
        })
    })
}

pub(super) fn deserialize_inline_only_map<'de, D, T>(deserializer: D) -> Result<T, D::Error>
where
    D: Deserializer<'de>,
    T: serde::de::DeserializeOwned,
{
    let raw = crate::evaluation::raw_json::RawJson::deserialize(deserializer)?.0;
    if raw_map_has_unhydrated_remote_config_metadata(&raw).map_err(D::Error::custom)? {
        return Err(D::Error::custom(
            crate::specs_adapter::remote_config_value_hydrator::unsupported_entity_error(),
        ));
    }
    serde_json::from_str(&raw).map_err(D::Error::custom)
}

#[derive(PartialEq, Debug, Default)] /* DO_NOT_CLONE */
pub struct SpecsHashMap(pub HashMap<InternedString, SpecPointer>);

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub(crate) struct SpecDecodeStats {
    pub(crate) total: usize,
    pub(crate) mmap: usize,
}

impl SpecDecodeStats {
    /// Runs one decode step with this response's counters and mmap project
    /// installed as thread-local context, then collects the updated counters.
    /// The transient project selection never becomes part of persisted stats.
    pub(crate) fn with_mmap_project<T>(
        &mut self,
        mmap_project_id: MmapProjectId,
        callback: impl FnOnce() -> T,
    ) -> T {
        let current_stats = *self;
        let (result, next_stats) = track_spec_decodes(|| {
            seed_spec_decode_stats(current_stats);
            InternedStore::with_mmap_project(mmap_project_id, callback)
        });
        *self = next_stats;
        result
    }
}

thread_local! {
    // Count representation while maps are already being materialized so telemetry does not
    // require another O(n) walk over production-sized specs. Delta decoding seeds this count from
    // the previous snapshot before applying its changes.
    static ACTIVE_SPEC_DECODE_STATS: Cell<Option<SpecDecodeStats>> = const { Cell::new(None) };
}

struct SpecDecodeStatsGuard {
    previous: Option<SpecDecodeStats>,
}

impl Drop for SpecDecodeStatsGuard {
    fn drop(&mut self) {
        ACTIVE_SPEC_DECODE_STATS.with(|stats| stats.set(self.previous));
    }
}

pub(crate) fn track_spec_decodes<T>(callback: impl FnOnce() -> T) -> (T, SpecDecodeStats) {
    let previous =
        ACTIVE_SPEC_DECODE_STATS.with(|stats| stats.replace(Some(SpecDecodeStats::default())));
    let guard = SpecDecodeStatsGuard { previous };
    let result = callback();
    let stats = ACTIVE_SPEC_DECODE_STATS.with(Cell::get).unwrap_or_default();
    drop(guard);
    (result, stats)
}

pub(crate) fn seed_spec_decode_stats(stats: SpecDecodeStats) {
    ACTIVE_SPEC_DECODE_STATS.with(|active| {
        if active.get().is_some() {
            active.set(Some(stats));
        }
    });
}

fn record_specs_cleared(values: &HashMap<InternedString, SpecPointer>) {
    ACTIVE_SPEC_DECODE_STATS.with(|active| {
        let Some(mut stats) = active.get() else {
            return;
        };

        stats.total -= values.len();
        stats.mmap -= values.values().filter(|value| value.is_mmap()).count();
        active.set(Some(stats));
    });
}

fn record_spec_change(previous_is_mmap: Option<bool>, next_is_mmap: Option<bool>) {
    ACTIVE_SPEC_DECODE_STATS.with(|active| {
        let Some(mut stats) = active.get() else {
            return;
        };

        if let Some(previous_is_mmap) = previous_is_mmap {
            stats.total -= 1;
            stats.mmap -= usize::from(previous_is_mmap);
        }
        if let Some(next_is_mmap) = next_is_mmap {
            stats.total += 1;
            stats.mmap += usize::from(next_is_mmap);
        }
        active.set(Some(stats));
    });
}

#[cfg(test)]
mod decode_stats_tests {
    use super::{SpecDecodeStats, record_spec_change, seed_spec_decode_stats, track_spec_decodes};

    #[test]
    fn seeded_stats_track_replacements_and_deletions() {
        let (_, stats) = track_spec_decodes(|| {
            seed_spec_decode_stats(SpecDecodeStats { total: 3, mmap: 2 });
            record_spec_change(Some(true), Some(false));
            record_spec_change(Some(false), None);
        });

        assert_eq!(stats, SpecDecodeStats { total: 2, mmap: 1 });
    }
}

impl<'de> Deserialize<'de> for SpecsHashMap {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        let raw_values: HashMap<InternedString, Box<RawValue>> =
            Deserialize::deserialize(deserializer)?;

        decode_raw_specs(raw_values, false, false)
    }
}

/// The shared preloader can cache all ordinary dynamic configs without
/// materializing remote values. Other spec maps and regular SDK parses retain
/// the strict pre-hydration guard.
pub(crate) fn deserialize_dynamic_configs<'de, D>(deserializer: D) -> Result<SpecsHashMap, D::Error>
where
    D: Deserializer<'de>,
{
    let raw_values: HashMap<InternedString, Box<RawValue>> =
        Deserialize::deserialize(deserializer)?;
    decode_raw_dynamic_configs(raw_values)
}

pub(crate) fn decode_raw_dynamic_configs<E: SerdeError, R: Borrow<RawValue>>(
    raw_values: HashMap<InternedString, R>,
) -> Result<SpecsHashMap, E> {
    decode_raw_specs(
        raw_values,
        should_skip_unhydrated_dynamic_configs_for_preload(),
        should_defer_lazy_dynamic_configs(),
    )
}

fn decode_raw_specs<E: SerdeError, R: Borrow<RawValue>>(
    raw_values: HashMap<InternedString, R>,
    skip_unhydrated_remote_configs: bool,
    defer_lazy_dynamic_configs: bool,
) -> Result<SpecsHashMap, E> {
    let strict = crate::specs_response::parse_options::is_strict_full();
    let preserve_session_update_mode = should_preserve_session_update_mode();
    let mut result = SpecsHashMap(HashMap::with_capacity(raw_values.len()));
    for (key, raw_value) in raw_values.into_iter() {
        let json_string = raw_value.borrow().get();
        if raw_spec_has_unhydrated_remote_config_metadata(json_string) {
            if defer_lazy_dynamic_configs
                && DynamicConfigLoadMode::from_json_spec(json_string) == DynamicConfigLoadMode::Lazy
            {
                match DeferredConfig::from_json(json_string) {
                    Ok(config) => {
                        result.insert(key, SpecPointer::from_deferred(config));
                    }
                    Err(error) => {
                        log_e!(TAG, "Failed to deserialize lazy config: {}", error);
                    }
                }
                continue;
            }
            if skip_unhydrated_remote_configs {
                continue;
            }
            return Err(E::custom(UNHYDRATED_JSON_REMOTE_CONFIG_METADATA_MESSAGE));
        }

        if strict {
            // A checksum hit alone cannot prove the payload actually decodes.
            let spec = serde_json::from_str(json_string).map_err(E::custom)?;
            result.insert(key, SpecPointer::from_spec(spec));
            continue;
        }

        match decode_inline_spec(&key, json_string, preserve_session_update_mode) {
            Ok(spec) => result.insert(key, spec),
            Err(e) => log_e!(TAG, "Failed to deserialize spec: {}", e),
        }
    }
    Ok(result)
}

fn decode_inline_spec(
    key: &InternedString,
    json_string: &str,
    preserve_session_update_mode: bool,
) -> serde_json::Result<SpecPointer> {
    let identity =
        LazyCell::new(|| SpecIdentity::parse(json_string, preserve_session_update_mode).ok());
    let preloaded = InternedStore::try_reuse_spec(key, |candidate| {
        let identity = identity.as_ref()?;
        if candidate.view().entity().as_str() != identity.entity
            || !candidate.matches_checksum(identity.checksum.as_deref())
        {
            return None;
        }
        candidate.matching_metadata(
            identity.served_version,
            identity.session_update_mode.as_deref(),
            preserve_session_update_mode,
        )
    });

    match preloaded {
        Some(mapped)
            if identity
                .as_ref()
                .and_then(|id| id.checksum.as_deref())
                .is_some_and(|checksum| !checksum.is_empty()) =>
        {
            Ok(mapped)
        }
        candidate => {
            let decoded = serde_json::from_str(json_string)?;
            // Without a checksum, compare the decoded rules and values before reuse.
            Ok(candidate
                .filter(|mapped| mapped.matches_owned_spec(&decoded))
                .unwrap_or_else(|| SpecPointer::from_spec(decoded)))
        }
    }
}

#[derive(Deserialize)]
struct SpecIdentityWithoutMode<'a> {
    #[serde(borrow)]
    checksum: Option<Cow<'a, str>>,
    #[serde(borrow)]
    entity: Cow<'a, str>,
    #[serde(rename = "servedVersion")]
    served_version: Option<u32>,
}

#[derive(Deserialize)]
struct SpecIdentity<'a> {
    #[serde(borrow)]
    checksum: Option<Cow<'a, str>>,
    #[serde(borrow)]
    entity: Cow<'a, str>,
    #[serde(rename = "servedVersion")]
    served_version: Option<u32>,
    #[serde(rename = "sessionUpdateMode", borrow)]
    session_update_mode: Option<Cow<'a, str>>,
}

impl<'a> SpecIdentity<'a> {
    fn parse(json: &'a str, preserve_mode: bool) -> serde_json::Result<Self> {
        if preserve_mode {
            return serde_json::from_str(json);
        }
        let identity: SpecIdentityWithoutMode = serde_json::from_str(json)?;
        Ok(Self {
            checksum: identity.checksum,
            entity: identity.entity,
            served_version: identity.served_version,
            session_update_mode: None,
        })
    }
}

impl Serialize for SpecsHashMap {
    fn serialize<S>(&self, _serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        self.0.serialize(_serializer)
    }
}

/// Feel free to add more HashMap pass-through methods here as needed.
impl SpecsHashMap {
    pub fn get(&self, key: &InternedString) -> Option<&SpecPointer> {
        self.0.get(key)
    }

    pub fn keys(&self) -> impl Iterator<Item = &InternedString> {
        self.0.keys()
    }

    pub fn iter(&self) -> impl Iterator<Item = (&InternedString, &SpecPointer)> {
        self.0.iter()
    }

    pub fn insert(&mut self, key: InternedString, value: SpecPointer) {
        let next_is_mmap = value.is_mmap();
        let previous = self.0.insert(key, value);
        record_spec_change(
            previous.as_ref().map(SpecPointer::is_mmap),
            Some(next_is_mmap),
        );
    }

    pub fn len(&self) -> usize {
        self.0.len()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub fn clear(&mut self) {
        record_specs_cleared(&self.0);
        self.0.clear();
    }

    pub fn remove(&mut self, key: &InternedString) -> Option<SpecPointer> {
        let previous = self.0.remove(key);
        record_spec_change(previous.as_ref().map(SpecPointer::is_mmap), None);
        previous
    }
}

/// A spec that can be shared across snapshots. Cloning a mapped handle
/// keeps its backing storage and avoids copying the rules and values.
#[derive(Clone /* Clone Ok because Arc or process-lifetime mmap */)]
pub struct SpecPointer {
    inner: SpecPointerInner,
}

#[derive(Clone)]
enum SpecPointerInner {
    Pointer(Arc<Spec>),
    Static(&'static Spec),
    Mmap(MmapSpecHandle<'static>),
    Deferred(Arc<DeferredConfig>),
    Direct(DirectSpecHandle),
}

// Keep SpecPointer compact for the other spec types and for V3 specs without parameters.
#[derive(Clone)]
enum DirectSpecHandle {
    Plain(&'static ArchivedDirectSpec),
    WithParameters(Arc<(&'static ArchivedDirectSpec, ExplicitParameters)>),
}

impl DirectSpecHandle {
    fn parts(&self) -> (&'static ArchivedDirectSpec, Option<&ExplicitParameters>) {
        match self {
            Self::Plain(spec) => (spec, None),
            Self::WithParameters(entry) => (entry.0, Some(&entry.1)),
        }
    }
}

impl SpecPointer {
    pub(crate) fn from_deferred(config: DeferredConfig) -> Self {
        Self {
            inner: SpecPointerInner::Deferred(Arc::new(config)),
        }
    }

    pub(crate) fn deferred(&self) -> Option<&Arc<DeferredConfig>> {
        match &self.inner {
            SpecPointerInner::Deferred(config) => Some(config),
            _ => None,
        }
    }

    /// Whether this diagnostic pointer still has unresolved lazy values.
    /// This is advisory: callers should use SDK evaluation methods for values,
    /// rather than pairing a readiness check with a separately obtained snapshot.
    pub fn has_pending_lazy_values(&self) -> bool {
        self.deferred()
            .is_some_and(|config| config.ready().is_none() || config.fallback.get().is_some())
    }

    /// Read the ready pointer once so evaluation cannot pair a pending
    /// template with the ready state from a concurrent completion.
    pub(crate) fn evaluation_view(
        &self,
    ) -> (SpecView<'_>, bool, Option<&crate::spec_store::ConditionMap>) {
        match &self.inner {
            SpecPointerInner::Deferred(config) => {
                if let Some((ready, conditions)) = config.fallback.get() {
                    (ready.pointer.view(), false, Some(conditions))
                } else if let Some(ready) = config.ready() {
                    (ready.pointer.view(), false, None)
                } else {
                    (SpecView::Owned(&config.template), true, None)
                }
            }
            _ => (self.view(), false, None),
        }
    }

    #[allow(non_snake_case)]
    pub fn Pointer(spec: Arc<Spec>) -> Self {
        Self {
            inner: SpecPointerInner::Pointer(spec),
        }
    }

    #[allow(non_snake_case)]
    pub fn Static(spec: &'static Spec) -> Self {
        Self {
            inner: SpecPointerInner::Static(spec),
        }
    }

    /// Returns spec metadata. While lazy values are pending, return values are
    /// empty metadata placeholders and must not be evaluated by the caller.
    /// Use SDK evaluation methods to obtain usable values.
    pub fn as_spec_ref(&self) -> &Spec {
        self.view().materialize()
    }

    /// Reads session update mode without materializing mmap-backed specs.
    pub fn session_update_mode(&self) -> Option<&str> {
        match &self.inner {
            SpecPointerInner::Direct(handle) => handle
                .parts()
                .0
                .session_update_mode
                .as_ref()
                .map(|mode| mode.as_str()),
            SpecPointerInner::Pointer(spec) => spec.session_update_mode.as_deref(),
            SpecPointerInner::Static(spec) => spec.session_update_mode.as_deref(),
            SpecPointerInner::Mmap(handle) => handle.is_live().then_some("live"),
            SpecPointerInner::Deferred(config) => config
                .available()
                .map(|ready| ready.pointer.session_update_mode())
                .unwrap_or_else(|| config.template.session_update_mode.as_deref()),
        }
    }

    /// Metadata view; pending lazy values are placeholders. Evaluation must use
    /// `evaluation_view` to read the view and readiness as one decision.
    pub(crate) fn view(&self) -> SpecView<'_> {
        match &self.inner {
            SpecPointerInner::Direct(handle) => {
                let (spec, parameters) = handle.parts();
                SpecView::Direct(spec, parameters)
            }
            SpecPointerInner::Pointer(spec) => SpecView::Owned(spec),
            SpecPointerInner::Deferred(config) => config
                .available()
                .map(|ready| ready.pointer.view())
                .unwrap_or_else(|| SpecView::Owned(&config.template)),
            SpecPointerInner::Static(spec) => SpecView::Owned(spec),
            SpecPointerInner::Mmap(handle) => SpecView::Archived(*handle),
        }
    }

    pub(crate) fn from_direct_mmap(spec: &'static ArchivedDirectSpec) -> Self {
        Self {
            inner: SpecPointerInner::Direct(match spec.materialize_explicit_parameters() {
                Some(parameters) => DirectSpecHandle::WithParameters(Arc::new((spec, parameters))),
                None => DirectSpecHandle::Plain(spec),
            }),
        }
    }

    pub(crate) fn from_mmap(spec: MmapSpecHandle<'static>) -> Self {
        Self {
            inner: SpecPointerInner::Mmap(spec),
        }
    }

    // Response parsers opt in to the incoming mode, even for an unchanged checksum.
    pub(crate) fn without_archived_mode(mut self) -> Self {
        if let SpecPointerInner::Mmap(handle) = &mut self.inner {
            *handle = handle.with_live(false);
        }
        self
    }

    /// Missing or empty checksums can match. In that case, compare content before reuse.
    pub(crate) fn matches_checksum(&self, checksum: Option<&str>) -> bool {
        self.view().checksum().map(|value| value.as_str()) == checksum
    }

    /// A checksum can stay the same when serving metadata changes.
    pub(crate) fn matching_metadata(
        &self,
        served_version: Option<u32>,
        session_update_mode: Option<&str>,
        preserve_mode: bool,
    ) -> Option<Self> {
        if self.view().served_version() != served_version {
            return None;
        }
        if preserve_mode {
            self.with_session_update_mode(session_update_mode)
        } else {
            Some(self.clone().without_archived_mode())
        }
    }

    pub(crate) fn stores_served_version(&self) -> bool {
        match &self.inner {
            SpecPointerInner::Mmap(handle) => handle.stores_served_version(),
            _ => true,
        }
    }

    pub(crate) fn with_session_update_mode(&self, mode: Option<&str>) -> Option<Self> {
        match &self.inner {
            SpecPointerInner::Mmap(handle) => {
                let live = match mode {
                    None => false,
                    Some("live") => true,
                    _ => return None,
                };
                Some(Self::from_mmap(handle.with_live(live)))
            }
            _ => (self.session_update_mode() == mode).then(|| self.clone()),
        }
    }

    pub(crate) fn matches_owned_spec(&self, spec: &Spec) -> bool {
        match &self.inner {
            SpecPointerInner::Direct(handle) => {
                // A refresh comparison must not populate the process-lifetime materialization cache.
                let (archived, parameters) = handle.parts();
                archived.to_spec(parameters) == *spec
            }
            SpecPointerInner::Mmap(handle) => {
                (!handle.is_live() || spec.session_update_mode.as_deref() == Some("live"))
                    && handle.matches(spec)
            }
            SpecPointerInner::Pointer(existing) => existing.as_ref() == spec,
            SpecPointerInner::Static(existing) => *existing == spec,
            SpecPointerInner::Deferred(_) => false,
        }
    }

    pub(crate) fn into_pointer(self) -> Option<Arc<Spec>> {
        match self.inner {
            SpecPointerInner::Pointer(spec) => Some(spec),
            SpecPointerInner::Direct(_)
            | SpecPointerInner::Static(_)
            | SpecPointerInner::Mmap(_)
            | SpecPointerInner::Deferred(_) => None,
        }
    }

    pub(crate) fn is_mmap(&self) -> bool {
        matches!(
            self.inner,
            SpecPointerInner::Mmap(_) | SpecPointerInner::Direct(_)
        )
    }
}

impl Serialize for SpecPointer {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        match &self.inner {
            SpecPointerInner::Pointer(spec) => spec.serialize(serializer),
            SpecPointerInner::Deferred(config) => {
                match config.ready().filter(|_| config.fallback.get().is_none()) {
                    Some(ready) => ready.pointer.serialize(serializer),
                    None => Err(serde::ser::Error::custom(
                        "Cannot export specs while a lazy dynamic config is unresolved",
                    )),
                }
            }
            SpecPointerInner::Static(spec) => spec.serialize(serializer),
            SpecPointerInner::Direct(handle) => {
                let (spec, parameters) = handle.parts();
                spec.to_spec(parameters).serialize(serializer)
            }
            SpecPointerInner::Mmap(handle) => handle.serialize(serializer),
        }
    }
}

impl Serialize for MmapSpecHandle<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let spec = self;
        let session_update_mode = spec.is_live().then_some("live");
        let field_count = 7
            + usize::from(spec.checksum().is_some())
            + usize::from(spec.explicit_parameters().is_some())
            + usize::from(spec.has_shared_params().is_some())
            + usize::from(spec.is_active().is_some())
            + usize::from(spec.version().is_some())
            + usize::from(spec.served_version().is_some())
            + usize::from(spec.target_app_ids().is_some())
            + usize::from(spec.forward_all_exposures().is_some())
            + usize::from(spec.fields_used().is_some())
            + usize::from(spec.use_new_layer_eval().is_some())
            + usize::from(session_update_mode.is_some());
        let mut state = serializer.serialize_struct("Spec", field_count)?;
        if let Some(checksum) = spec.checksum().as_ref() {
            state.serialize_field("checksum", &MmapString(checksum))?;
        }
        state.serialize_field("type", &MmapString(spec.spec_type()))?;
        state.serialize_field("salt", &MmapString(spec.salt()))?;
        state.serialize_field("defaultValue", &MmapReturnable(spec.default_value()))?;
        state.serialize_field("enabled", spec.enabled())?;
        state.serialize_field("rules", &MmapRules(spec.rules()))?;
        state.serialize_field("idType", &MmapString(spec.id_type()))?;
        if let Some(parameters) = spec.explicit_parameters().as_ref() {
            state.serialize_field("explicitParameters", &MmapStrings(parameters))?;
        }
        state.serialize_field("entity", &MmapString(spec.entity()))?;
        if let Some(value) = spec.has_shared_params().as_ref() {
            state.serialize_field("hasSharedParams", value)?;
        }
        if let Some(value) = spec.is_active().as_ref() {
            state.serialize_field("isActive", value)?;
        }
        if let Some(value) = spec.version().as_ref() {
            state.serialize_field("version", &value.to_native())?;
        }
        if let Some(value) = spec.served_version() {
            state.serialize_field("servedVersion", &value)?;
        }
        if let Some(values) = spec.target_app_ids().as_ref() {
            state.serialize_field("targetAppIDs", &MmapStrings(values))?;
        }
        if let Some(value) = spec.forward_all_exposures().as_ref() {
            state.serialize_field("forwardAllExposures", value)?;
        }
        if let Some(values) = spec.fields_used().as_ref() {
            state.serialize_field("fieldsUsed", &MmapStrings(values))?;
        }
        if let Some(value) = spec.use_new_layer_eval().as_ref() {
            state.serialize_field("useNewLayerEval", value)?;
        }
        if let Some(value) = session_update_mode {
            state.serialize_field("sessionUpdateMode", value)?;
        }
        state.end()
    }
}

struct MmapString<'a>(&'a ArchivedU64);

impl Serialize for MmapString<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serializer.serialize_str(mmap_string(self.0))
    }
}

struct MmapStrings<'a>(&'a ArchivedVec<ArchivedU64>);

impl Serialize for MmapStrings<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let mut sequence = serializer.serialize_seq(Some(self.0.len()))?;
        for value in self.0.iter() {
            sequence.serialize_element(&MmapString(value))?;
        }
        sequence.end()
    }
}

struct MmapRules<'a>(&'a ArchivedVec<ArchivedMmapRule>);

impl Serialize for MmapRules<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let mut sequence = serializer.serialize_seq(Some(self.0.len()))?;
        for rule in self.0.iter() {
            sequence.serialize_element(&MmapRule(rule))?;
        }
        sequence.end()
    }
}

struct MmapRule<'a>(&'a ArchivedMmapRule);

impl Serialize for MmapRule<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let rule = self.0;
        let field_count = 6
            + usize::from(rule.salt.is_some())
            + usize::from(rule.group_name.is_some())
            + usize::from(rule.config_delegate.is_some())
            + usize::from(rule.is_experiment_group.is_some())
            + usize::from(rule.sampling_rate.is_some());
        let mut state = serializer.serialize_struct("Rule", field_count)?;
        state.serialize_field("name", &MmapString(&rule.name))?;
        state.serialize_field("passPercentage", &rule.pass_percentage.to_native())?;
        state.serialize_field("returnValue", &MmapReturnable(&rule.return_value))?;
        state.serialize_field("id", &MmapString(&rule.id))?;
        if let Some(value) = rule.salt.as_ref() {
            state.serialize_field("salt", &MmapString(value))?;
        }
        state.serialize_field("conditions", &MmapStrings(&rule.conditions))?;
        state.serialize_field("idType", &MmapDynamicString(&rule.id_type))?;
        if let Some(value) = rule.group_name.as_ref() {
            state.serialize_field("groupName", &MmapString(value))?;
        }
        if let Some(value) = rule.config_delegate.as_ref() {
            state.serialize_field("configDelegate", &MmapString(value))?;
        }
        if let Some(value) = rule.is_experiment_group.as_ref() {
            state.serialize_field("isExperimentGroup", value)?;
        }
        if let Some(value) = rule.sampling_rate.as_ref() {
            state.serialize_field("samplingRate", &value.to_native())?;
        }
        state.end()
    }
}

struct MmapDynamicString<'a>(&'a ArchivedMmapDynamicString);

impl Serialize for MmapDynamicString<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        let value = mmap_string(&self.0.value);
        match value.parse::<bool>() {
            Ok(value) => serializer.serialize_bool(value),
            Err(_) => serializer.serialize_str(value),
        }
    }
}

struct MmapReturnable<'a>(&'a ArchivedMmapReturnable);

impl Serialize for MmapReturnable<'_> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        InternedStore::get_mmap_returnable(self.0).serialize(serializer)
    }
}

fn mmap_string(hash: &ArchivedU64) -> &'static str {
    InternedStore::get_mmap_string(hash.to_native())
        .expect("validated mmap string reference must exist")
}

impl SpecPointer {
    pub fn from_spec(spec: Spec) -> Self {
        Self::Pointer(Arc::new(spec))
    }
}

impl PartialEq for SpecPointer {
    fn eq(&self, other: &Self) -> bool {
        match (&self.inner, &other.inner) {
            (SpecPointerInner::Deferred(left), SpecPointerInner::Deferred(right)) => {
                left.matches(right)
            }
            (SpecPointerInner::Deferred(_), _) | (_, SpecPointerInner::Deferred(_)) => false,
            (SpecPointerInner::Direct(left), SpecPointerInner::Direct(right))
                if std::ptr::eq(left.parts().0, right.parts().0) =>
            {
                true
            }
            (SpecPointerInner::Mmap(left), SpecPointerInner::Mmap(right))
                if left.address() == right.address() =>
            {
                left.is_live() == right.is_live()
            }
            _ => self.as_spec_ref() == other.as_spec_ref(),
        }
    }
}

impl std::fmt::Debug for SpecPointer {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match &self.inner {
            SpecPointerInner::Pointer(spec) => {
                formatter.debug_tuple("Pointer").field(spec).finish()
            }
            SpecPointerInner::Static(spec) => formatter.debug_tuple("Static").field(spec).finish(),
            SpecPointerInner::Mmap(handle) if handle.is_live() => formatter.write_str("MmapLive"),
            SpecPointerInner::Mmap(_) => formatter.write_str("Mmap"),
            SpecPointerInner::Deferred(config) => formatter
                .debug_struct("Deferred")
                .field("ready", &config.ready().is_some())
                .finish(),
            SpecPointerInner::Direct(_) => formatter.write_str("DirectMmap"),
        }
    }
}
