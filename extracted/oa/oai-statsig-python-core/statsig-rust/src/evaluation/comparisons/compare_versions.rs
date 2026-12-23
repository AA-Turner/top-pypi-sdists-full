use std::{cmp::Ordering, num::ParseIntError};

use crate::{
    evaluation::evaluator_value::EvaluatorValueRef, specs_response::spec_types::ConditionOperator,
    unwrap_or_return, user::user_value::UserValueRef,
};

pub(crate) fn compare_versions<'a>(
    left: UserValueRef<'_>,
    right: impl Into<EvaluatorValueRef<'a>>,
    op: ConditionOperator,
) -> bool {
    let right = right.into();
    let left_str = unwrap_or_return!(left.string_value(), false);
    let right_str = unwrap_or_return!(right.string_value(), false);

    let Ok(order) = compare_version_parts(numeric_parts(left_str), numeric_parts(right_str)) else {
        return false;
    };

    match op {
        ConditionOperator::VersionGt => order.is_gt(),
        ConditionOperator::VersionGte => order.is_ge(),
        ConditionOperator::VersionLt => order.is_lt(),
        ConditionOperator::VersionLte => order.is_le(),
        ConditionOperator::VersionEq => order.is_eq(),
        ConditionOperator::VersionNeq => order.is_ne(),
        _ => false,
    }
}

fn numeric_parts(version: &str) -> impl Iterator<Item = Result<i128, ParseIntError>> + '_ {
    version
        .split('-')
        .next()
        .unwrap_or("")
        .split('.')
        .map(|part| part.trim().parse())
}

// Ordinary targeting parses lazily. GCIR passes fully validated components from the snapshot.
pub(crate) fn compare_version_parts<T: Default + Ord>(
    mut left: impl Iterator<Item = Result<T, ParseIntError>>,
    mut right: impl Iterator<Item = Result<T, ParseIntError>>,
) -> Result<Ordering, ParseIntError> {
    loop {
        let a = left.next().transpose()?;
        let b = right.next().transpose()?;
        if a.is_none() && b.is_none() {
            return Ok(Ordering::Equal);
        }
        let order = a.unwrap_or_default().cmp(&b.unwrap_or_default());
        if !order.is_eq() {
            return Ok(order);
        }
    }
}

#[cfg(test)]
mod tests {
    use crate::evaluation::comparisons::compare_versions;
    use crate::specs_response::spec_types::ConditionOperator;
    use crate::{dyn_value, test_only_make_eval_value};

    #[test]
    fn test_version_comparison_equal() {
        let left = dyn_value!("1.2.3");
        let right = test_only_make_eval_value!("1.2.3");

        let result = compare_versions((&left).into(), &right, ConditionOperator::VersionEq);
        assert!(result);
    }

    #[test]
    fn test_version_comparison_greater_than() {
        let left = dyn_value!("1.2.4");
        let right = test_only_make_eval_value!("1.2.3");

        let result = compare_versions((&left).into(), &right, ConditionOperator::VersionGt);
        assert!(result);
    }

    #[test]
    fn test_version_comparison_less_than() {
        let left = dyn_value!("1.2.3");
        let right = test_only_make_eval_value!("1.2.4");

        let result = compare_versions((&left).into(), &right, ConditionOperator::VersionLt);
        assert!(result);
    }
}
