use pyo3::IntoPyObjectExt;
use pyo3::prelude::*;
use pyo3_stub_gen::{PyStubType, TypeInfo};
use serde_json::Value;
use statsig_rust::{DynamicValue, StatsigUserValue, dyn_value, log_w};
use std::{
    collections::{HashMap, HashSet},
    str,
};

const TAG: &str = stringify!(ValidPrimitivesPy);

#[derive(FromPyObject, IntoPyObject, Clone)]
pub enum ValidArrayItemPy {
    Bool(bool),
    Int(i64),
    Float(f64),
    String(String),
}

impl ValidArrayItemPy {
    pub fn into_dynamic_value(self) -> DynamicValue {
        match self {
            ValidArrayItemPy::String(s) => dyn_value!(s),
            ValidArrayItemPy::Int(i) => dyn_value!(i),
            ValidArrayItemPy::Float(f) => dyn_value!(f),
            ValidArrayItemPy::Bool(b) => dyn_value!(b),
        }
    }

    pub fn into_user_value(self) -> StatsigUserValue {
        match self {
            ValidArrayItemPy::String(value) => StatsigUserValue::from(value),
            ValidArrayItemPy::Int(value) => StatsigUserValue::from(value),
            ValidArrayItemPy::Float(value) => StatsigUserValue::from(value),
            ValidArrayItemPy::Bool(value) => StatsigUserValue::from(value),
        }
    }
}

#[derive(IntoPyObject)]
pub enum ValidArrayItemPyRef<'a> {
    Bool(bool),
    Int(i128),
    Float(f64),
    String(&'a str),
}

#[derive(Clone)]
pub enum ValidPrimitivesPy {
    Bool(bool),
    Float(f64),
    Int(i64),
    Array(Vec<Option<ValidArrayItemPy>>),
    String(String),
    Dictionary(HashMap<String, Option<ValidPrimitivesPy>>),
}

// With experimental-inspect, deriving OUTPUT_TYPE recurses through Dictionary.
// Keep the default Any for both enums. PyStubType supplies the public types.
impl<'py> IntoPyObject<'py> for ValidPrimitivesPy {
    type Target = PyAny;
    type Output = Bound<'py, PyAny>;
    type Error = PyErr;

    fn into_pyobject(self, py: Python<'py>) -> PyResult<Self::Output> {
        match self {
            Self::Bool(value) => value.into_bound_py_any(py),
            Self::Float(value) => value.into_bound_py_any(py),
            Self::Int(value) => value.into_bound_py_any(py),
            Self::Array(value) => value.into_bound_py_any(py),
            Self::String(value) => value.into_bound_py_any(py),
            Self::Dictionary(value) => value.into_bound_py_any(py),
        }
    }
}

impl<'a, 'py> FromPyObject<'a, 'py> for ValidPrimitivesPy {
    type Error = pyo3::PyErr;

    fn extract(ob: Borrowed<'a, 'py, PyAny>) -> PyResult<Self> {
        if let Ok(b) = ob.extract::<bool>() {
            return Ok(ValidPrimitivesPy::Bool(b));
        }

        if let Ok(i) = ob.extract::<i64>() {
            return Ok(ValidPrimitivesPy::Int(i));
        }

        if let Ok(f) = ob.extract::<f64>() {
            return Ok(ValidPrimitivesPy::Float(f));
        }

        if let Ok(s) = ob.extract::<Vec<Option<ValidArrayItemPy>>>() {
            return Ok(ValidPrimitivesPy::Array(s));
        }

        if let Ok(s) = ob.extract::<String>() {
            return Ok(ValidPrimitivesPy::String(s));
        }

        if let Ok(dict) = ob.extract::<HashMap<String, Option<ValidPrimitivesPy>>>() {
            return Ok(ValidPrimitivesPy::Dictionary(dict));
        }

        log_w!(
            TAG,
            "Invalid ValidPrimitivesPy: {:?}. Valid types are: int, float, bool, str, list[str, int, float, bool], dict[str, Union[str, int, float, bool]]. Defaulting to empty string.",
            ob
        );

        Ok(ValidPrimitivesPy::String(String::new()))
    }
}

impl PyStubType for ValidPrimitivesPy {
    fn type_output() -> TypeInfo {
        TypeInfo {
            name: "typing.Union[builtins.str, builtins.int, builtins.float, builtins.bool, typing.List[typing.Optional[typing.Union[builtins.str, builtins.int, builtins.float, builtins.bool]]]]".to_string(),
            source_module: None,
            import: HashSet::from(["builtins".into(), "typing".into()]),
            type_refs: HashMap::new(),
        }
    }
}

impl ValidPrimitivesPy {
    pub fn into_dynamic_value(self) -> DynamicValue {
        match self {
            ValidPrimitivesPy::Int(i) => dyn_value!(i),
            ValidPrimitivesPy::Float(f) => dyn_value!(f),
            ValidPrimitivesPy::Bool(b) => dyn_value!(b),
            ValidPrimitivesPy::String(s) => dyn_value!(s),
            ValidPrimitivesPy::Array(a) => {
                let mapped = a
                    .into_iter()
                    .map(|v| match v {
                        Some(v) => v.into_dynamic_value(),
                        None => DynamicValue::new(),
                    })
                    .collect::<Vec<_>>();
                dyn_value!(mapped)
            }
            ValidPrimitivesPy::Dictionary(dict) => {
                let converted: HashMap<String, DynamicValue> = dict
                    .into_iter()
                    .map(|(k, v)| {
                        (
                            k,
                            match v {
                                Some(v) => v.into_dynamic_value(),
                                None => DynamicValue::new(),
                            },
                        )
                    })
                    .collect();
                dyn_value!(converted)
            }
        }
    }

    pub fn into_user_value(self) -> StatsigUserValue {
        match self {
            ValidPrimitivesPy::Int(value) => StatsigUserValue::from(value),
            ValidPrimitivesPy::Float(value) => StatsigUserValue::from(value),
            ValidPrimitivesPy::Bool(value) => StatsigUserValue::from(value),
            ValidPrimitivesPy::String(value) => StatsigUserValue::from(value),
            ValidPrimitivesPy::Array(values) => StatsigUserValue::from_array(
                values
                    .into_iter()
                    .map(|value| match value {
                        Some(value) => value.into_user_value(),
                        None => StatsigUserValue::new(),
                    })
                    .collect(),
            ),
            ValidPrimitivesPy::Dictionary(values) => StatsigUserValue::from_object(
                values
                    .into_iter()
                    .map(|(key, value)| {
                        (
                            key,
                            match value {
                                Some(value) => value.into_user_value(),
                                None => StatsigUserValue::new(),
                            },
                        )
                    })
                    .collect(),
            ),
        }
    }
}

pub enum ValidPrimitivesPyRef<'a> {
    Bool(bool),
    Float(f64),
    Int(i128),
    Array(Vec<Option<ValidArrayItemPyRef<'a>>>),
    String(&'a str),
    Dictionary(HashMap<String, Option<ValidPrimitivesPyRef<'a>>>),
}

impl<'py> IntoPyObject<'py> for ValidPrimitivesPyRef<'_> {
    type Target = PyAny;
    type Output = Bound<'py, PyAny>;
    type Error = PyErr;

    fn into_pyobject(self, py: Python<'py>) -> PyResult<Self::Output> {
        match self {
            Self::Bool(value) => value.into_bound_py_any(py),
            Self::Float(value) => value.into_bound_py_any(py),
            Self::Int(value) => value.into_bound_py_any(py),
            Self::Array(value) => value.into_bound_py_any(py),
            Self::String(value) => value.into_bound_py_any(py),
            Self::Dictionary(value) => value.into_bound_py_any(py),
        }
    }
}

impl PyStubType for ValidPrimitivesPyRef<'_> {
    fn type_output() -> TypeInfo {
        TypeInfo {
            name: "typing.Union[builtins.str, builtins.int, builtins.float, builtins.bool, typing.List[typing.Optional[typing.Union[builtins.str, builtins.int, builtins.float, builtins.bool]]]]".to_string(),
            source_module: None,
            import: HashSet::from(["builtins".into(), "typing".into()]),
            type_refs: HashMap::new(),
        }
    }
}

impl<'a> ValidPrimitivesPyRef<'a> {
    pub fn from_dynamic_value(value: &'a DynamicValue) -> Option<Self> {
        let json_value = &value.json_value;

        if let Value::String(v) = json_value {
            return Some(ValidPrimitivesPyRef::String(v.as_str()));
        }

        if let Value::Number(v) = json_value {
            if let Some(v) = v.as_i64() {
                return Some(ValidPrimitivesPyRef::Int(v.into()));
            } else if let Some(v) = v.as_u64() {
                return Some(ValidPrimitivesPyRef::Int(v.into()));
            } else if let Some(v) = v.as_f64() {
                return Some(ValidPrimitivesPyRef::Float(v));
            }
        }

        if let Value::Bool(v) = json_value {
            return Some(ValidPrimitivesPyRef::Bool(*v));
        }

        if let Some(ref value) = value.array_value {
            let mut mapped: Vec<Option<ValidArrayItemPyRef<'a>>> = Vec::with_capacity(value.len());
            for v in value {
                mapped.push(json_value_to_valid_array_item_py(&v.json_value));
            }
            return Some(ValidPrimitivesPyRef::Array(mapped));
        }

        if let Some(ref value) = value.object_value {
            return Some(ValidPrimitivesPyRef::Dictionary(
                value
                    .iter()
                    .map(|(k, v)| (k.clone(), ValidPrimitivesPyRef::from_dynamic_value(v)))
                    .collect(),
            ));
        }

        None
    }

    pub fn from_user_value(value: &'a StatsigUserValue) -> Option<Self> {
        match value {
            StatsigUserValue::Null => None,
            StatsigUserValue::Bool(value) => Some(ValidPrimitivesPyRef::Bool(*value)),
            StatsigUserValue::Int { value, .. } => Some(ValidPrimitivesPyRef::Int(*value)),
            StatsigUserValue::Float { value, .. } => Some(ValidPrimitivesPyRef::Float(*value)),
            StatsigUserValue::String(value) => {
                Some(ValidPrimitivesPyRef::String(value.value.as_str()))
            }
            StatsigUserValue::Array { values, .. } => Some(ValidPrimitivesPyRef::Array(
                values
                    .iter()
                    .map(user_value_to_valid_array_item_py)
                    .collect(),
            )),
            StatsigUserValue::Object { values, .. } => Some(ValidPrimitivesPyRef::Dictionary(
                values
                    .iter()
                    .map(|(key, value)| (key.clone(), Self::from_user_value(value)))
                    .collect(),
            )),
        }
    }
}

fn user_value_to_valid_array_item_py(value: &StatsigUserValue) -> Option<ValidArrayItemPyRef<'_>> {
    match value {
        StatsigUserValue::Null => None,
        StatsigUserValue::Bool(value) => Some(ValidArrayItemPyRef::Bool(*value)),
        StatsigUserValue::Int { value, .. } => Some(ValidArrayItemPyRef::Int(*value)),
        StatsigUserValue::Float { value, .. } => Some(ValidArrayItemPyRef::Float(*value)),
        StatsigUserValue::String(value) => Some(ValidArrayItemPyRef::String(value.value.as_str())),
        StatsigUserValue::Array { .. } | StatsigUserValue::Object { .. } => {
            Some(ValidArrayItemPyRef::String(""))
        }
    }
}

fn json_value_to_valid_array_item_py(value: &Value) -> Option<ValidArrayItemPyRef<'_>> {
    match value {
        Value::Null => None,
        Value::String(v) => Some(ValidArrayItemPyRef::String(v.as_str())),
        Value::Number(v) => {
            if let Some(v) = v.as_i64() {
                Some(ValidArrayItemPyRef::Int(v.into()))
            } else if let Some(v) = v.as_u64() {
                Some(ValidArrayItemPyRef::Int(v.into()))
            } else if let Some(v) = v.as_f64() {
                Some(ValidArrayItemPyRef::Float(v))
            } else {
                Some(ValidArrayItemPyRef::String(""))
            }
        }
        Value::Bool(v) => Some(ValidArrayItemPyRef::Bool(*v)),
        _ => Some(ValidArrayItemPyRef::String("")),
    }
}
