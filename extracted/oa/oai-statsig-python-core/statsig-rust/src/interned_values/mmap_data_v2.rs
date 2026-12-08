macro_rules! archived_fields {
    ($($field:ident: $ty:ty,)*) => {$(
        pub(crate) fn $field(self) -> &'a rkyv::Archived<$ty> {
            match self {
                Self::Previous(archive, ..) => &archive.$field,
                Self::Current(archive, ..) => &archive.$field,
            }
        }
    )*};
}

pub(crate) use archived_fields;

mod evaluator_value;
mod spec;
mod spec_content_hash;

use std::{collections::HashMap, sync::Arc};

use rkyv::{
    Archive, Deserialize as RkyvDeserialize, Serialize as RkyvSerialize,
    with::{Identity, Unshare},
};

use crate::evaluation::rkyv_value::RkyvValue;

use super::interned_store::MapKVVec;

pub(crate) use evaluator_value::{
    ArchivedMmapEvaluatorValue, ArchivedMmapEvaluatorValueType, MmapEvaluatorValue,
    MmapEvaluatorValueType,
};
#[cfg(test)]
pub(crate) use spec::MmapReturnable;
pub(crate) use spec::{
    ArchivedMmapDynamicString, ArchivedMmapReturnable, ArchivedMmapRule, ArchivedMmapSpec,
    MmapSpec, MmapSpecHandle,
};
#[cfg(test)]
pub(crate) use spec_content_hash::spec_content_hash;

#[derive(Archive, RkyvDeserialize, RkyvSerialize)]
#[rkyv(bytecheck(bounds(__C: rkyv::validation::ArchiveContext)))]
pub(crate) struct MmapDataV2<V: SpecLayout = Current> {
    pub(crate) format_version: u32,
    #[rkyv(with = MapKVVec<Identity, Unshare>)]
    pub(crate) strings: Vec<(u64, Arc<String>)>,
    #[rkyv(with = MapKVVec<Identity, Unshare>)]
    pub(crate) returnables: Vec<(u64, Arc<HashMap<String, RkyvValue>>)>,
    pub(crate) evaluator_values: HashMap<u64, MmapEvaluatorValue>,
    pub(crate) feature_gates: HashMap<u64, MmapSpec<V>>,
    pub(crate) dynamic_configs: HashMap<u64, MmapSpec<V>>,
    pub(crate) layer_configs: HashMap<u64, MmapSpec<V>>,
}

// Writers use CURRENT. To retire a reader, set PREVIOUS to None.
// On a bump, move CURRENT to PREVIOUS and define the new SpecLayout below.
const CURRENT: u32 = 3;
pub(crate) const PREVIOUS: Option<u32> = Some(2);

// With no fallback, both reader variants use the current layout so the old
// SpecLayout implementation can be deleted.
const PREVIOUS_LAYOUT: u32 = match PREVIOUS {
    Some(version) => {
        assert!(version < CURRENT);
        version
    }
    None => CURRENT,
};
pub(crate) type Current = Format<CURRENT>;
pub(crate) type Previous = Format<PREVIOUS_LAYOUT>;

pub(crate) struct Format<const VERSION: u32>;

pub(crate) trait SpecLayout: Sized {
    type ServedVersion: Archive;
    type SessionUpdateMode: Archive;
    const STORES_SERVED_VERSION: bool;
    fn is_live(spec: &ArchivedMmapSpec<Self>) -> bool;
    fn served_version(spec: &ArchivedMmapSpec<Self>) -> Option<u32>;
}

impl SpecLayout for Format<2> {
    type ServedVersion = ();
    type SessionUpdateMode = ();
    const STORES_SERVED_VERSION: bool = false;

    fn is_live(_: &ArchivedMmapSpec<Self>) -> bool {
        false
    }

    fn served_version(_: &ArchivedMmapSpec<Self>) -> Option<u32> {
        None
    }
}

// Release 0.45.0 used this byte as padding. Keep the v3 record stride.
const _: () = {
    type V3 = ArchivedMmapSpec<Format<3>>;
    assert!(std::mem::size_of::<V3>() == 160);
    assert!(std::mem::offset_of!(V3, session_update_mode) == 154);
};

impl SpecLayout for Format<3> {
    type ServedVersion = Option<u32>;
    type SessionUpdateMode = u8;
    const STORES_SERVED_VERSION: bool = true;

    fn is_live(spec: &ArchivedMmapSpec<Self>) -> bool {
        spec.session_update_mode == 1
    }

    fn served_version(spec: &ArchivedMmapSpec<Self>) -> Option<u32> {
        spec.served_version.as_ref().map(|v| v.to_native())
    }
}

impl MmapDataV2 {
    pub(crate) const FORMAT_VERSION: u32 = CURRENT;
}

// Cargo features unify across dependencies. Both persisted formats require 32-bit offsets.
const _: () = assert!(
    rkyv::primitive::FixedUsize::BITS == 32,
    "V2 and V3 mmap formats require 32-bit rkyv offsets"
);

#[cfg(test)]
impl ArchivedMmapDataV2 {
    pub(crate) fn find_returnable_value_for_test(
        &self,
        key: &str,
    ) -> Option<&crate::evaluation::rkyv_value::ArchivedRkyvValue> {
        self.returnables
            .iter()
            .find_map(|(_, returnable)| returnable.get(key))
    }
}

impl Default for MmapDataV2 {
    fn default() -> Self {
        Self {
            format_version: Self::FORMAT_VERSION,
            strings: Vec::new(),
            returnables: Vec::new(),
            evaluator_values: HashMap::new(),
            feature_gates: HashMap::new(),
            dynamic_configs: HashMap::new(),
            layer_configs: HashMap::new(),
        }
    }
}
