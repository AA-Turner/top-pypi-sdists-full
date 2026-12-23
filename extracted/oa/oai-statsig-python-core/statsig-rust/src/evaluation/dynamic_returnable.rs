use std::{borrow::Cow, collections::HashMap, num::NonZeroU64, sync::Arc};

use rkyv::{collections::swiss_table::ArchivedHashMap, string::ArchivedString};
use serde::{Deserialize, Deserializer, Serialize, Serializer, ser::SerializeMap};
use serde_json::{Value as JsonValue, value::to_raw_value};

use crate::{
    evaluation::{
        raw_json::RawJson,
        rkyv_value::{ArchivedRkyvValue, RkyvValue, archived_object_eq, stable_object_hash},
    },
    hashing,
    interned_values::InternedStore,
    log_e,
};

const TAG: &str = "DynamicReturnable";

lazy_static::lazy_static! {
    static ref EMPTY_DYNAMIC_RETURNABLE: DynamicReturnable = DynamicReturnable {
        hash: 0,
        value: DynamicReturnableValue::Null,
        stable_hash: NonZeroU64::new(hashing::hash_u64_slice(&[0])),
    };

    static ref TRUE_DYNAMIC_RETURNABLE: DynamicReturnable = DynamicReturnable {
        hash: 0,
        value: DynamicReturnableValue::Bool(true),
        stable_hash: NonZeroU64::new(hashing::hash_u64_slice(&[1, 1])),
    };

    static ref FALSE_DYNAMIC_RETURNABLE: DynamicReturnable = DynamicReturnable {
        hash: 0,
        value: DynamicReturnableValue::Bool(false),
        stable_hash: NonZeroU64::new(hashing::hash_u64_slice(&[1, 0])),
    };

}

#[derive(Clone, Debug)]
pub struct DynamicReturnable {
    pub hash: u64,
    pub value: DynamicReturnableValue,
    stable_hash: Option<NonZeroU64>,
}

impl DynamicReturnable {
    pub fn empty() -> Self {
        EMPTY_DYNAMIC_RETURNABLE.clone()
    }

    pub fn from_bool(value: bool) -> Self {
        if value {
            TRUE_DYNAMIC_RETURNABLE.clone()
        } else {
            FALSE_DYNAMIC_RETURNABLE.clone()
        }
    }

    pub fn from_map(value: HashMap<String, JsonValue>) -> Self {
        let raw_value = match to_raw_value(&value) {
            Ok(raw_value) => raw_value,
            Err(e) => {
                log_e!(TAG, "Failed to convert map to raw value: {}", e);
                return Self::empty();
            }
        };

        InternedStore::get_or_intern_returnable(Cow::Owned(raw_value))
    }

    pub fn get_bool(&self) -> Option<bool> {
        match self.value {
            DynamicReturnableValue::Bool(value) => Some(value),
            _ => None,
        }
    }

    pub fn get_json_archived_ref(
        &self,
    ) -> Option<&'static ArchivedHashMap<ArchivedString, ArchivedRkyvValue>> {
        match self.value {
            DynamicReturnableValue::JsonArchived(v) => Some(v),
            _ => None,
        }
    }

    pub fn get_json_pointer_ref(&self) -> Option<&HashMap<String, RkyvValue>> {
        match &self.value {
            DynamicReturnableValue::JsonPointer(v) => Some(v.as_ref()),
            DynamicReturnableValue::JsonStatic(v) => Some(v),
            _ => None,
        }
    }

    pub fn get_json(&self) -> Option<HashMap<String, JsonValue>> {
        match &self.value {
            DynamicReturnableValue::JsonPointer(v) => rkyv_hashmap_to_owned_json(v.as_ref()),
            DynamicReturnableValue::JsonStatic(v) => rkyv_hashmap_to_owned_json(v),
            DynamicReturnableValue::JsonArchived(v) => archived_hashmap_to_owned(v).map_or_else(
                |e| {
                    log_e!(TAG, "Failed to convert archived json. Error: {}", e);
                    None
                },
                Some,
            ),
            _ => None,
        }
    }

    pub fn get_hash(&self) -> u64 {
        self.hash
    }

    pub(crate) fn get_stable_hash(&self) -> u64 {
        if let Some(hash) = self.stable_hash {
            return hash.get();
        }

        if matches!(&self.value, DynamicReturnableValue::JsonArchived(_)) {
            if let Some(hash) = InternedStore::get_mmap_returnable_stable_hash(self.hash) {
                return hash;
            }
        }

        stable_hash(&self.value)
    }

    pub(crate) fn from_interned_value(hash: u64, value: DynamicReturnableValue) -> Self {
        let stable_hash = stable_hash(&value);
        Self::from_cached_value(hash, value, stable_hash)
    }

    // The interner supplies the hash paired with this backing value.
    pub(crate) fn from_cached_value(
        hash: u64,
        value: DynamicReturnableValue,
        stable_hash: u64,
    ) -> Self {
        Self {
            hash,
            value,
            stable_hash: NonZeroU64::new(stable_hash),
        }
    }

    pub(crate) fn from_archived_value(
        hash: u64,
        value: &'static ArchivedHashMap<ArchivedString, ArchivedRkyvValue>,
    ) -> Self {
        Self {
            hash,
            value: DynamicReturnableValue::JsonArchived(value),
            stable_hash: None,
        }
    }

    #[cfg(test)]
    pub(crate) fn has_inline_stable_hash(&self) -> bool {
        self.stable_hash.is_some()
    }
}

impl PartialEq for DynamicReturnable {
    fn eq(&self, other: &Self) -> bool {
        self.hash == other.hash && self.value == other.value
    }
}

fn stable_hash(value: &DynamicReturnableValue) -> u64 {
    match value {
        DynamicReturnableValue::Null => hashing::hash_u64_slice(&[0]),
        DynamicReturnableValue::Bool(value) => hashing::hash_u64_slice(&[1, u64::from(*value)]),
        DynamicReturnableValue::JsonPointer(value) => owned_returnable_stable_hash(value),
        DynamicReturnableValue::JsonStatic(value) => owned_returnable_stable_hash(value),
        DynamicReturnableValue::JsonArchived(value) => archived_returnable_stable_hash(value),
    }
}

pub(crate) fn owned_returnable_stable_hash(value: &HashMap<String, RkyvValue>) -> u64 {
    stable_object_hash(value.iter().map(|(key, value)| (key.as_str(), value)))
}

pub(crate) fn archived_returnable_stable_hash(
    value: &ArchivedHashMap<ArchivedString, ArchivedRkyvValue>,
) -> u64 {
    stable_object_hash(value.iter().map(|(key, value)| (key.as_str(), value)))
}

impl<'de> Deserialize<'de> for DynamicReturnable {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        Self::from_raw_json(&RawJson::deserialize(deserializer)?.0)
            .map_err(serde::de::Error::custom)
    }
}

impl DynamicReturnable {
    pub(crate) fn from_raw_json(raw: &str) -> serde_json::Result<Self> {
        if crate::specs_response::parse_options::is_strict_full() {
            return InternedStore::parse_snapshot_returnable(raw);
        }
        Ok(InternedStore::get_or_intern_returnable_json(raw))
    }
}

impl Serialize for DynamicReturnable {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        match &self.value {
            DynamicReturnableValue::JsonPointer(raw) => raw.serialize(serializer),
            DynamicReturnableValue::JsonStatic(raw) => raw.serialize(serializer),
            DynamicReturnableValue::JsonArchived(raw) => {
                let mut map = serializer.serialize_map(Some(raw.len()))?;
                for (key, value) in raw.iter() {
                    map.serialize_entry(key.as_str(), value)?;
                }
                map.end()
            }
            DynamicReturnableValue::Null => serializer.serialize_none(),
            DynamicReturnableValue::Bool(value) => serializer.serialize_bool(*value),
        }
    }
}

// ------------------------------------------------------------------------------- [ DynamicReturnableValue ]

#[derive(Clone, Debug)]
pub enum DynamicReturnableValue {
    Null,
    Bool(bool),
    JsonPointer(Arc<HashMap<String, RkyvValue>>),
    JsonStatic(&'static HashMap<String, RkyvValue>),
    JsonArchived(&'static ArchivedHashMap<ArchivedString, ArchivedRkyvValue>),
}

impl PartialEq for DynamicReturnableValue {
    fn eq(&self, other: &Self) -> bool {
        use DynamicReturnableValue::{Bool, JsonArchived, JsonPointer, JsonStatic, Null};
        match (self, other) {
            (Null, Null) => true,
            (Bool(a), Bool(b)) => a == b,
            (JsonPointer(a), JsonPointer(b)) => a.as_ref() == b.as_ref(),
            (JsonStatic(a), JsonStatic(b)) => a == b,
            (JsonArchived(a), JsonArchived(b)) => std::ptr::eq(*a, *b) || a == b,
            (JsonPointer(a), JsonStatic(b)) | (JsonStatic(b), JsonPointer(a)) => a.as_ref() == *b,
            (JsonPointer(a), JsonArchived(b)) | (JsonArchived(b), JsonPointer(a)) => {
                archived_object_eq(a, b)
            }
            (JsonStatic(a), JsonArchived(b)) | (JsonArchived(b), JsonStatic(a)) => {
                archived_object_eq(a, b)
            }
            _ => false,
        }
    }
}

// ------------------------------------------------------------------------------- [ Rkyv Helper ]

fn rkyv_hashmap_to_owned_json(
    raw: &HashMap<String, RkyvValue>,
) -> Option<HashMap<String, JsonValue>> {
    match serde_json::to_value(raw) {
        Ok(JsonValue::Object(o)) => Some(o.into_iter().collect()),
        Ok(_) => None,
        Err(e) => {
            log_e!(TAG, "Failed to convert json. Error: {}", e);
            None
        }
    }
}

fn archived_hashmap_to_owned(
    raw: &'static ArchivedHashMap<ArchivedString, ArchivedRkyvValue>,
) -> Result<HashMap<String, JsonValue>, serde_json::Error> {
    let mut taken: HashMap<String, JsonValue> = HashMap::new();
    for (key, value) in raw.iter() {
        taken.insert(key.as_str().to_string(), serde_json::to_value(value)?);
    }

    Ok(taken)
}
