use std::{collections::HashSet, sync::LazyLock};

use crate::{
    ClientInitResponseOptions,
    evaluation::{
        comparisons::compare_version_parts, evaluator::SpecType,
        evaluator_context::EvaluatorContext,
    },
    interned_string::InternedString,
    specs_response::{param_store_types::Parameter, spec_types::SpecsResponseFull},
};

use super::evaluation_plan::GcirEvaluationPlan;

// Capture the local control once for both snapshot preparation and request evaluation.
static ENABLED: LazyLock<bool> = LazyLock::new(|| {
    matches!(
        std::env::var("STATSIG_ENABLE_GCIR_VERSION_LIMITS").as_deref(),
        Ok("true" | "1")
    )
});

#[derive(Debug, Hash)]
pub struct TargetAppVersion {
    app: String,
    field: String,
    version: AppVersion,
}

fn version_field<'a>(specs: &'a SpecsResponseFull, app: &str) -> Option<&'a str> {
    let apps = specs
        .gcir_config
        .as_ref()?
        .target_app_max_versions
        .as_ref()?
        .as_object()?;
    if apps.len() != 1 || app.is_empty() {
        return None;
    }
    apps.get(app)?
        .get("version_field")?
        .as_str()
        .filter(|s| !s.is_empty())
}

pub(crate) fn prepare_version_filter(
    specs: &SpecsResponseFull,
    app: &str,
    resolve: impl FnOnce(&str) -> Option<String>,
) -> Option<(ClientInitResponseOptions, u64)> {
    if !*ENABLED {
        return None;
    }
    let field = version_field(specs, app)?;
    let version = TargetAppVersion {
        version: AppVersion::parse(&resolve(field)?)?,
        app: app.to_owned(),
        field: field.to_owned(),
    };
    let marker = crate::hashing::hash_one((&specs.company_id, &version));
    Some((
        ClientInitResponseOptions {
            target_app_version: Some(Box::new(version)),
            ..Default::default()
        },
        marker,
    ))
}

#[derive(Debug, Hash)]
pub(crate) struct AppVersion([u64; 4]);

impl AppVersion {
    pub(super) fn exceeds(&self, max: &Self) -> bool {
        compare_version_parts(self.0.into_iter().map(Ok), max.0.into_iter().map(Ok))
            .is_ok_and(std::cmp::Ordering::is_gt)
    }

    pub(super) fn for_request<'a>(
        context: &EvaluatorContext,
        options: &'a ClientInitResponseOptions,
    ) -> Option<&'a Self> {
        let selected = options.target_app_version.as_ref()?;
        let app = context.app_id?.string_value.as_ref()?.value.as_str();
        (selected.app == app && version_field(context.specs_data, app)? == selected.field)
            .then_some(&selected.version)
    }

    // Only ordered numeric releases are supported. Validate every component before comparing.
    pub(crate) fn parse(version: &str) -> Option<Self> {
        let mut parts = [0; 4];
        for (index, part) in version.split('.').enumerate() {
            if part.len() > 16 || !part.bytes().all(|b| b.is_ascii_digit()) {
                return None;
            }
            // Also accept integer build numbers, up to the JSON safe integer limit.
            let value = part.parse().ok()?;
            if value > (1u64 << 53) - 1 {
                return None;
            }
            *parts.get_mut(index)? = value;
        }
        Some(Self(parts))
    }
}

pub(crate) fn attach_max_versions(specs: &SpecsResponseFull, plan: &mut GcirEvaluationPlan) {
    if !*ENABLED {
        return;
    }
    let Some(apps) = specs
        .gcir_config
        .as_ref()
        .and_then(|config| config.target_app_max_versions.as_ref())
        .and_then(|apps| apps.as_object())
    else {
        return;
    };
    // Only single-app scopes can opt in.
    let Some((app, policy)) = apps
        .iter()
        .next()
        .filter(|(app, _)| apps.len() == 1 && !app.is_empty())
    else {
        return;
    };
    let Some(bounds) = policy.get("bounds").and_then(|b| b.as_object()) else {
        return;
    };
    let app = InternedString::from_string_uninterned(app.clone());
    let referenced: HashSet<&str> = specs
        .param_stores
        .iter()
        .flat_map(|stores| stores.values())
        .flat_map(|store| store.parameters.values())
        .filter_map(|parameter| match parameter {
            Parameter::Gate(p) => Some(p.gate_name.as_str()),
            Parameter::DynamicConfig(p) => Some(p.config_name.as_str()),
            Parameter::Experiment(p) => Some(p.experiment_name.as_str()),
            Parameter::Layer(p) => Some(p.layer_name.as_str()),
            Parameter::StaticValue(_) => None,
        })
        .collect();

    for (entries, source) in [
        (&mut plan.feature_gates, &specs.feature_gates),
        (&mut plan.dynamic_configs, &specs.dynamic_configs),
        (&mut plan.layer_configs, &specs.layer_configs),
    ] {
        for entry in entries {
            let section = match entry.spec_type {
                SpecType::Gate if entry.entity.as_str() == "feature_gate" => "feature_gates",
                SpecType::DynamicConfig if entry.entity.as_str() == "dynamic_config" => {
                    "dynamic_configs"
                }
                SpecType::Experiment if entry.entity.as_str() == "experiment" => "experiments",
                SpecType::Layer if entry.entity.as_str() == "layer" => "layer_configs",
                _ => continue,
            };
            let name = entry.name.as_str();
            let Some(max) = bounds
                .get(section)
                .and_then(|values| values.get(name))
                .and_then(|value| value.as_str())
                .and_then(AppVersion::parse)
            else {
                continue;
            };
            if referenced.contains(name)
                || !entry
                    .target_app_ids
                    .as_ref()
                    .is_some_and(|ids| ids.contains(&app))
                || source
                    .get(&entry.name)
                    .is_some_and(|s| s.session_update_mode() == Some("live"))
            {
                continue;
            }
            entry.max_version = Some(Box::new(max));
        }
    }
}
