use std::{borrow::Cow, collections::BTreeMap};

use super::evaluation_data::SpecView;
use crate::specs_response::spec_types::Condition;

pub(super) enum SegmentDecision {
    Continue,
    Decided(bool),
    NeedsList,
}

type ListKey<'a> = (Cow<'a, str>, Cow<'a, str>); // (list name, ID type)

// Can this rule match, given that all earlier rules missed?
#[derive(PartialEq, Eq)]
enum FallthroughMatch<'a> {
    Never,
    Always,
    IfMembership(ListKey<'a>, bool),
    Unknown, // Can't reduce the remaining conditions to one list check.
}

#[derive(Default)]
pub(super) struct PossibleSegmentMatches<'a> {
    pub membership: Option<bool>,
    possible_rules: Vec<usize>,
    // Same user throughout this segment. These memberships are known only
    // on the path where all earlier rules failed to match.
    on_fallthrough: BTreeMap<ListKey<'a>, bool>,
}

impl<'a> PossibleSegmentMatches<'a> {
    pub fn into_owned(self) -> PossibleSegmentMatches<'static> {
        PossibleSegmentMatches {
            membership: self.membership,
            possible_rules: self.possible_rules,
            on_fallthrough: self
                .on_fallthrough
                .into_iter()
                .map(|((name, id_type), value)| {
                    (
                        (
                            Cow::Owned(name.into_owned()),
                            Cow::Owned(id_type.into_owned()),
                        ),
                        value,
                    )
                })
                .collect(),
        }
    }

    pub fn observe_unknown_rule(
        &mut self,
        spec: SpecView<'_>,
        index: usize,
        unknowns: &[&'a Condition],
        outcome: Option<bool>,
    ) -> SegmentDecision {
        let on_fallthrough = self.classify_on_fallthrough(unknowns);
        if matches!(on_fallthrough, FallthroughMatch::Never) {
            return SegmentDecision::Continue;
        }

        match outcome {
            Some(value) if self.membership.is_none_or(|prior| prior == value) => {
                self.membership = Some(value);
                if matches!(on_fallthrough, FallthroughMatch::Always) {
                    return SegmentDecision::Decided(value);
                }
            }
            // Even when several conditions are unknown, a later rule that would
            // also satisfy an earlier one can never select a different result.
            _ if self
                .possible_rules
                .iter()
                .any(|&earlier| spec.rule_requires_all_conditions_of(index, earlier)) =>
            {
                return SegmentDecision::Continue;
            }
            _ => return SegmentDecision::NeedsList,
        }

        // If this rule misses, its only undecided condition must be false.
        if let FallthroughMatch::IfMembership(key, required) = on_fallthrough {
            self.on_fallthrough.insert(key, !required);
        }
        self.possible_rules.push(index);
        SegmentDecision::Continue
    }

    fn classify_on_fallthrough(&self, unknowns: &[&'a Condition]) -> FallthroughMatch<'a> {
        use FallthroughMatch::*;

        let mut result = Always;
        for condition in unknowns {
            let Some((key, required)) = condition.unit_id_list_check() else {
                result = Unknown;
                continue;
            };
            let key = (Cow::Borrowed(key.0), Cow::Borrowed(key.1));
            match self.on_fallthrough.get(&key) {
                Some(&known) if known != required => return Never,
                Some(_) => (),
                None if result == Always => result = IfMembership(key, required),
                None if result == IfMembership(key.clone(), required) => (),
                None => result = Unknown,
            }
        }
        result
    }
}
