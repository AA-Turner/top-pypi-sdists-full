//! Gujarati. num2words2 writes the masculine ordinal (પહેલો, પાંચમો); the
//! feminine ends in -ી (પહેલી, બીજી), the neuter in -ું (પહેલું) and the
//! plural / oblique in -ા (પહેલા) (#156).

use super::suffix::{map_last, swap_first};

pub fn variants(norm: &str) -> Vec<String> {
    let mut out: Vec<String> = map_last(norm, |t| {
        swap_first(t, &[("ી", "ો"), ("ું", "ો"), ("ા", "ો")])
    })
    .into_iter()
    .collect();
    // The gender forms of the older compound too: "વીસ છમી" -> "વીસ છમો".
    for v in std::iter::once(norm.to_string()).chain(out.clone()) {
        if let Some(k) = legacy_compound(&v) {
            out.push(k);
        }
    }
    out
}

/// num2words2 up to 1.0.20 wrote a compound ordinal as its tens, a space, and
/// the unit with the ordinal suffix ("વીસ છમો", 26th); from 1.0.21 it glues the
/// cardinal ("છવીસમો"). The older spelling maps to the renderer's own key.
pub(super) fn legacy_compound(norm: &str) -> Option<String> {
    let (tens, unit_ord) = norm.split_once(' ')?;
    if unit_ord.contains(' ') {
        return None;
    }
    let r = num2words2_core::get_lang_by_key("gu")?;
    let render = |n: i64, ordinal: bool| {
        let n = num_bigint::BigInt::from(n);
        let w = if ordinal {
            r.to_ordinal(&n)
        } else {
            r.to_cardinal(&n)
        };
        w.ok().map(|w| crate::normalize(&w))
    };
    // The suffix as the renderer writes it on a regular unit: 5th "પાંચમો".
    let suffix = render(5, true)?
        .strip_prefix(render(5, false)?.as_str())?
        .to_string();
    let unit = unit_ord.strip_suffix(suffix.as_str())?;
    let t = crate::lookup_norm("gu", tens, false, &[]).ok().flatten()?;
    let u = crate::lookup_norm("gu", unit, false, &[]).ok().flatten()?;
    if !(t % 10 == 0 && (20..=90).contains(&t) && (1..=9).contains(&u)) {
        return None;
    }
    render(t + u, true)
}

#[cfg(test)]
mod tests {
    #[test]
    fn gujarati_compound_ordinal_of_both_renderers() {
        // num2words2 1.0.21 "છવીસમો", 1.0.20 "વીસ છમો" (26th).
        for input in ["છવીસમો", "વીસ છમો"] {
            assert_eq!(
                crate::lookup("gu", input, true, &[]),
                Ok(Some(26)),
                "{input}"
            );
        }
    }

    #[test]
    fn gujarati_feminine_and_neuter_ordinals_issue_156() {
        for (input, want) in [("પહેલી", 1), ("બીજી", 2), ("પહેલું", 1), ("પાંચમી", 5)]
        {
            assert_eq!(
                crate::lookup("gu", input, true, &[]),
                Ok(Some(want)),
                "{input}"
            );
        }
    }
}
