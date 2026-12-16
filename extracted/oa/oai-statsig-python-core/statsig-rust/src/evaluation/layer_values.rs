use std::collections::{HashMap, hash_map::Entry};

use rkyv::{collections::swiss_table::ArchivedHashMap, string::ArchivedString};
use serde_json::Value;

use crate::evaluation::dynamic_returnable::DynamicReturnable;
use crate::evaluation::evaluation_data::{InternedStrRef, ReturnableRef};
use crate::evaluation::rkyv_value::{ArchivedRkyvValue, RkyvValue};
use crate::hashing::hash_one;
use crate::interned_string::InternedString;
use crate::interned_values::InternedStore;

type RuleIds = HashMap<InternedString, InternedString>;

pub(super) struct LayerValues {
    values: Values,
    rule_ids: RuleIds,
}

enum Values {
    Json(HashMap<String, Value>),
    Native(NativeValues),
}

impl LayerValues {
    pub(super) fn new(native: bool) -> Self {
        let values = if native {
            Values::Native(NativeValues::Empty)
        } else {
            Values::Json(HashMap::new())
        };
        Self {
            values,
            rule_ids: HashMap::new(),
        }
    }

    pub(super) fn add(&mut self, value: ReturnableRef<'_>, rule_id: InternedStrRef<'_>) {
        match &mut self.values {
            Values::Json(values) => {
                let Some(incoming) = value.json_value() else {
                    return;
                };
                for (key, value) in incoming {
                    if let Entry::Vacant(entry) = values.entry(key) {
                        let parameter = InternedString::from_string_uninterned(entry.key().clone());
                        entry.insert(value);
                        self.rule_ids.insert(parameter, rule_id.to_interned());
                    }
                }
            }
            Values::Native(values) => {
                values.add(value.to_owned(), rule_id.to_interned(), &mut self.rule_ids);
            }
        }
    }

    pub(super) fn finish(
        mut self,
        default: ReturnableRef<'_>,
        reuse_default_only: bool,
    ) -> (DynamicReturnable, RuleIds) {
        let default_rule_id = InternedString::default_rule_id_ref();
        if reuse_default_only && matches!(&self.values, Values::Json(values) if values.is_empty()) {
            let value = default.to_owned();
            if let Some(object) = LayerObject::new(&value) {
                object.fill_rule_ids(&mut self.rule_ids, default_rule_id);
                return (value, self.rule_ids);
            }
        }

        self.add(default, default_rule_id.into());
        let value = match self.values {
            Values::Json(values) => DynamicReturnable::from_map(values),
            Values::Native(values) => values.finish(&mut self.rule_ids),
        };
        (value, self.rule_ids)
    }
}

/// A layer with one contributing object can keep the original mmap backing.
enum NativeValues {
    Empty,
    Single(DynamicReturnable, InternedString),
    Merged(HashMap<String, RkyvValue>),
}

impl NativeValues {
    fn add(&mut self, value: DynamicReturnable, rule_id: InternedString, rule_ids: &mut RuleIds) {
        let Some(incoming) = LayerObject::new(&value).filter(|value| !value.is_empty()) else {
            return;
        };
        match self {
            Self::Empty => *self = Self::Single(value, rule_id),
            Self::Single(first, first_rule_id) => {
                let first = LayerObject::new(first).expect("single layer returnable is an object");
                if incoming.is_covered_by(&first) {
                    return;
                }
                let mut merged = HashMap::new();
                first.add_missing(&mut merged, first_rule_id, rule_ids);
                incoming.add_missing(&mut merged, &rule_id, rule_ids);
                *self = Self::Merged(merged);
            }
            Self::Merged(merged) => incoming.add_missing(merged, &rule_id, rule_ids),
        }
    }

    fn finish(self, rule_ids: &mut RuleIds) -> DynamicReturnable {
        match self {
            Self::Empty => DynamicReturnable::from_map(HashMap::new()),
            Self::Single(value, rule_id) => {
                let object =
                    LayerObject::new(&value).expect("single layer returnable is an object");
                object.fill_rule_ids(rule_ids, &rule_id);
                value
            }
            Self::Merged(values) => InternedStore::intern_layer_map(values),
        }
    }
}

enum LayerObject<'a> {
    Mmap(&'static ArchivedHashMap<ArchivedString, ArchivedRkyvValue>),
    Owned(&'a HashMap<String, RkyvValue>),
}

impl<'a> LayerObject<'a> {
    fn new(value: &'a DynamicReturnable) -> Option<Self> {
        if let Some(mapped) = value.get_json_archived_ref() {
            Some(Self::Mmap(mapped))
        } else {
            value.get_json_pointer_ref().map(Self::Owned)
        }
    }

    fn is_empty(&self) -> bool {
        match self {
            Self::Mmap(map) => map.is_empty(),
            Self::Owned(map) => map.is_empty(),
        }
    }

    fn contains_key(&self, key: &str) -> bool {
        match self {
            Self::Mmap(map) => map.get(key).is_some(),
            Self::Owned(map) => map.contains_key(key),
        }
    }

    fn is_covered_by(&self, previous: &Self) -> bool {
        match self {
            Self::Mmap(map) => map.keys().all(|key| previous.contains_key(key.as_str())),
            Self::Owned(map) => map.keys().all(|key| previous.contains_key(key)),
        }
    }

    fn fill_rule_ids(&self, out: &mut RuleIds, rule_id: &InternedString) {
        match self {
            Self::Mmap(map) => out.extend(map.keys().map(|key| {
                let key = key.as_str();
                let parameter = InternedString::from_static(hash_one(key.as_bytes()), key);
                (parameter, rule_id.clone())
            })),
            Self::Owned(map) => out.extend(map.keys().map(|key| {
                (
                    InternedString::from_string_uninterned(key.clone()),
                    rule_id.clone(),
                )
            })),
        }
    }

    fn add_missing(
        &self,
        out: &mut HashMap<String, RkyvValue>,
        rule_id: &InternedString,
        rule_ids: &mut RuleIds,
    ) {
        match self {
            Self::Mmap(map) => {
                for (key, value) in map.iter() {
                    let key = key.as_str();
                    if out.contains_key(key) {
                        continue;
                    }
                    // The validated returnable contains only JSON primitives,
                    // strings, arrays and objects with value-owned children.
                    let value = rkyv::deserialize::<RkyvValue, rkyv::rancor::Error>(value)
                        .expect("validated layer returnable can be copied");
                    out.insert(key.to_owned(), value);
                    let parameter = InternedString::from_static(hash_one(key.as_bytes()), key);
                    rule_ids.insert(parameter, rule_id.clone());
                }
            }
            Self::Owned(map) => {
                for (key, value) in map.iter() {
                    if out.contains_key(key.as_str()) {
                        continue;
                    }
                    out.insert(key.clone(), value.clone());
                    rule_ids.insert(
                        InternedString::from_string_uninterned(key.clone()),
                        rule_id.clone(),
                    );
                }
            }
        }
    }
}
