//! fr of Belgium and Switzerland (#7257, gladia-4's French tens): 70, 80 and
//! 90 are one word, "septante", "huitante" (or "octante") and "nonante", and
//! their units follow as after any tens: "nonante-neuf" = 99, "septante et
//! un" = 71, "huitante-deux" = 82, "deux cent nonante" = 290.
//!
//! Each is respelled into the renderer's French words for its value
//! ("quatre-vingt-dix-neuf"), which the walk reads with the words around it.

use super::{n, render, tight, Edit, Word};
use crate::constants::{FR_AND_WORD, FR_COMPOUND_HYPHEN, FR_MAX_UNIT, FR_REGIONAL_TENS};

/// The value of a regional tens word, normalised ("nonante" = 90).
fn tens_value(norm: &str) -> Option<i64> {
    FR_REGIONAL_TENS
        .iter()
        .find(|(w, _)| n(w) == norm)
        .map(|&(_, v)| v)
}

/// The unit 1..9 `word` says ("neuf", "un", "une").
fn unit_value(lang: &str, word: &str) -> Option<i64> {
    if word.is_empty() || !word.chars().all(char::is_alphabetic) {
        return None;
    }
    match super::super::words2num(word, lang, super::TO_CARDINAL).ok()? {
        crate::w2n_lang_en::W2nValue::Int(v) => i64::try_from(v)
            .ok()
            .filter(|v| (1..=FR_MAX_UNIT).contains(v)),
        _ => None,
    }
}

/// Does `text` hold a regional tens word at all? A cheap test, so that a
/// French sentence without one never builds the word list.
pub(super) fn has_regional_tens(text: &str) -> bool {
    let lower = text.to_ascii_lowercase();
    FR_REGIONAL_TENS.iter().any(|(w, _)| lower.contains(w))
}

/// The edits of a text: each regional tens, with its unit, respelled.
pub(super) fn fr_edits(lang: &str, ws: &[Word]) -> Vec<Edit> {
    let mut edits = Vec::new();
    let mut i = 0;
    while i < ws.len() {
        i += regional_tens(lang, ws, i, &mut edits).unwrap_or(1);
    }
    edits
}

/// "nonante-neuf" / "nonante neuf" / "septante et un" / "nonante" at `ws[i]`.
/// Returns the words consumed.
fn regional_tens(lang: &str, ws: &[Word], i: usize, edits: &mut Vec<Edit>) -> Option<usize> {
    let w = &ws[i];
    let norm = w.norm();
    // "nonante-neuf": the tens and its unit in one hyphenated word.
    let (head, glued) = match norm.split_once(FR_COMPOUND_HYPHEN) {
        Some((h, u)) => (h, Some(u)),
        None => match norm.split_once(' ') {
            // `normalize` makes the hyphen between two letters a space.
            Some((h, u)) => (h, Some(u)),
            None => (norm, None),
        },
    };
    let tens = tens_value(head)?;
    let (value, last) = if let Some(unit) = glued {
        (tens + unit_value(lang, unit)?, i)
    } else if let Some(u) = ws
        .get(i + 2)
        .filter(|_| tight(ws, i) && tight(ws, i + 1))
        .filter(|_| ws[i + 1].norm() == n(FR_AND_WORD))
        .and_then(|u| unit_value(lang, u.core))
        // Only "un"/"une" takes "et" ("septante et un"); "septante et huit"
        // is two numbers, as "entre septante et huit cents" is a range.
        .filter(|&u| u == 1)
    {
        // "septante et un".
        (tens + u, i + 2)
    } else if let Some(u) = ws
        .get(i + 1)
        .filter(|_| tight(ws, i))
        .and_then(|u| unit_value(lang, u.core))
    {
        // "nonante neuf", the hyphen not written.
        (tens + u, i + 1)
    } else {
        (tens, i)
    };
    let with = format!("{}{}{}", w.lead, render(lang, value)?, ws[last].trail);
    edits.push((w.start, ws[last].end, with));
    Some(last + 1 - i)
}

#[cfg(test)]
mod tests {
    use super::super::respell;
    use crate::w2n_sentence::words2num_sentence;

    fn read(text: &str) -> String {
        words2num_sentence(text, "fr", "cardinal", false).unwrap()
    }

    #[test]
    fn regional_tens_are_read_7257() {
        assert_eq!(read("nonante-neuf"), "99");
        assert_eq!(read("septante et un"), "71");
        assert_eq!(read("nonante neuf"), "99");
        assert_eq!(read("huitante-deux francs"), "82 francs");
        assert_eq!(read("il a septante ans"), "il a 70 ans");
        assert_eq!(read("mille neuf cent nonante-neuf"), "1999");
    }

    #[test]
    fn every_tens_word_and_its_unit_7257() {
        assert_eq!(read("octante-trois"), "83");
        assert_eq!(read("huitante sept"), "87");
        assert_eq!(read("septante et une"), "71");
    }

    #[test]
    fn other_texts_are_left_to_the_walk_7257() {
        assert_eq!(respell("il a septante", "es"), None);
        assert_eq!(respell("quatre-vingt-dix", "fr"), None);
        assert_eq!(respell("il a dit bonjour", "fr"), None);
        // fr_BE and fr_CH read their own tens: no respelling there.
        assert_eq!(respell("nonante-neuf", "fr_BE"), None);
        assert_eq!(respell("nonante-neuf", "fr_CH"), None);
        assert_eq!(
            words2num_sentence("nonante-neuf", "fr_BE", "cardinal", false).unwrap(),
            "99"
        );
    }

    #[test]
    fn a_unit_that_does_not_belong_to_the_tens_stays_apart_7257() {
        // "et" joins only "un"/"une": the respelling keeps "et huit" apart,
        // and the walk then reads it as it reads standard French.
        assert_eq!(
            respell("septante et huit", "fr").as_deref(),
            Some("soixante-dix et huit")
        );
        assert_eq!(read("septante et huit"), read("soixante-dix et huit"));
        assert_eq!(read("septante et demi"), "70 et demi");
        // A mark between the words ends the number.
        assert_eq!(read("nonante, neuf"), "90, 9");
        // "dix" is no unit of the tens.
        assert_eq!(read("nonante dix"), "90 10");
    }
}
