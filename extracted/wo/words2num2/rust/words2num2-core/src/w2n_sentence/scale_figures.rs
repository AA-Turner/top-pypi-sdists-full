//! A figure said before a scale word is one number with it (#7257): it "25
//! mila" -> "25000", es "2 millones" -> "2000000", de "83 Millionen" ->
//! "83000000", as English "10 thousand" and the spelled form ("venticinque
//! mila") already read.
//!
//! The figure is written out in words in place, so the walker reads it with
//! the scale word and whatever follows ("3 milioni e duecento mila" ->
//! "3200000"), the way [`super::en_join_figures_into_words`] does for English.
//! Only a whole integer figure joins: a decimal keeps its scale word ("2,5
//! millones", "1.5 millions", like English "1.2 billion dollars"), and so does a
//! figure in a group of figures ("1 500 millions", a phone number or a code).
//! A figure that goes on from a number said just before it stays too: in a
//! range with the scale word said twice ("2 millones y 3 millones", "2 mila 2
//! mila") the walker would read the second count into the first amount.

use num_bigint::BigInt;

use super::{
    ends_with_terminal_punct, holds_digit, is_unicode_digit, py_str_isspace, rstrip_punct,
    to_ascii_digits, Converter, W2nValue,
};
use crate::constants::MIN_FIGURE_SCALE;

/// A figure that may join the scale word after it: the digits of any script
/// ("3 آلاف", "٣ آلاف", "३ हज़ार" are 3000, #12596), no leading zero ("007"
/// is a code, not a count).
fn joinable_figure(token: &str) -> Option<BigInt> {
    if token.is_empty() || !token.chars().all(is_unicode_digit) {
        return None;
    }
    let ascii = to_ascii_digits(token);
    if ascii.len() > 1 && ascii.starts_with('0') {
        return None;
    }
    ascii.parse::<BigInt>().ok()
}

/// The value of `word` when it is a scale word of the language, a thousand and
/// up (it "mila", es "millones", da "millioner"): a power of ten the table reads
/// on its own. The hundred stays out: fr "3 cents" is no 300.
fn scale_value(converter: &Converter, word: &str) -> Option<BigInt> {
    if holds_digit(word) || !super::is_scale_word(converter, word, MIN_FIGURE_SCALE) {
        return None;
    }
    match converter.to_cardinal(word) {
        Ok(W2nValue::Int(v)) if v >= BigInt::from(MIN_FIGURE_SCALE) => Some(v),
        _ => None,
    }
}

/// A part that is a number: a figure or a number word ("3", "mila", "tre").
fn is_number_part(converter: &Converter, part: &str) -> bool {
    holds_digit(part) || converter.is_number_word(&rstrip_punct(part).to_lowercase())
}

/// Does the figure at a part go on from a number said just before it? The
/// part before it is a number ("2 mila 2 mila", a digit group "1 500"), or
/// the one before that is, with one word between them that ends no sentence:
/// the connector of a range ("2 millones y 3 millones", "2 millions et 3").
fn goes_on_from_number(converter: &Converter, prev: Option<&str>, prev2: Option<&str>) -> bool {
    match prev {
        Some(p) if is_number_part(converter, p) => true,
        Some(p) if ends_with_terminal_punct(p) => false,
        Some(_) => prev2.is_some_and(|q| is_number_part(converter, q)),
        None => false,
    }
}

/// Every figure of `parts` right before a scale word of a reverse-table
/// language, written in words when the two read back as their product ("25"
/// -> "venticinque" before "mila"). The part is replaced in place, so the glue
/// and the part count stay what the walk expects. A figure that goes on from
/// a number just before it stays ([`goes_on_from_number`]).
pub(super) fn join_figures_into_scales(converter: &Converter, parts: &mut [String]) {
    let Converter::Table(key) = converter else {
        return;
    };
    let Some(renderer) = num2words2_core::get_lang_by_key(key) else {
        return;
    };
    // The two words before the current one, as said (before any rewrite).
    let mut prev: Option<String> = None;
    let mut prev2: Option<String> = None;
    for i in 0..parts.len() {
        if py_str_isspace(&parts[i]) {
            continue;
        }
        let goes_on = goes_on_from_number(converter, prev.as_deref(), prev2.as_deref());
        prev2 = prev.replace(parts[i].clone());
        if goes_on {
            continue;
        }
        let Some(value) = joinable_figure(&parts[i]) else {
            continue;
        };
        let Some(j) = (i + 1..parts.len()).find(|&k| !py_str_isspace(&parts[k])) else {
            continue;
        };
        let next = rstrip_punct(&parts[j]).to_lowercase();
        let Some(scale) = scale_value(converter, &next) else {
            continue;
        };
        let Ok(words) = renderer.to_cardinal(&value) else {
            continue;
        };
        // The walker reads no part with an interior comma.
        if words.contains(',') {
            continue;
        }
        // Written as words, the figure and the scale must read as their
        // product, never as two numbers or a different one.
        let product = &value * &scale;
        if !matches!(converter.to_cardinal(&format!("{words} {next}")), Ok(W2nValue::Int(v)) if v == product)
        {
            continue;
        }
        parts[i] = words;
    }
}

#[cfg(test)]
mod tests {
    use crate::w2n_sentence::words2num_sentence;

    fn read(text: &str, lang: &str) -> String {
        words2num_sentence(text, lang, crate::constants::TO_CARDINAL, false).unwrap()
    }

    /// The reading before this module: every figure a literal, the scale
    /// words read alone ("2 mila 2 mila" -> "2 1000 2 1000").
    fn read_masked(text: &str, lang: &str) -> String {
        let scale =
            |w: &str| words2num_sentence(w, lang, crate::constants::TO_CARDINAL, false).unwrap();
        text.split(' ')
            .map(|w| {
                if w.bytes().all(|b| b.is_ascii_digit()) {
                    w.to_string()
                } else {
                    scale(w)
                }
            })
            .collect::<Vec<_>>()
            .join(" ")
    }

    #[test]
    fn figure_before_scale_reads_as_one_number() {
        for (text, lang, expected) in [
            ("costa 25 mila euro", "it", "costa 25000 euro"),
            ("2 millones", "es", "2000000"),
            ("1 millón de habitantes", "es", "1000000 de habitantes"),
            ("12 millions", "fr", "12000000"),
            ("83 Millionen", "de", "83000000"),
            ("17 miljoen", "nl", "17000000"),
            ("3 millioner", "da", "3000000"),
            ("5 miljoner", "sv", "5000000"),
            ("5 millioner", "no", "5000000"),
            ("5 miljoonaa", "fi", "5000000"),
            ("25 mil euros", "pt", "25000 euros"),
            ("3 milioni e duecento mila", "it", "3200000"),
        ] {
            assert_eq!(read(text, lang), expected, "{lang} {text:?}");
        }
    }

    #[test]
    fn decimal_and_grouped_figures_keep_their_scale_word() {
        for (text, lang) in [
            ("2,5 millones", "es"),
            ("1,5 millions", "fr"),
            ("1.5 millions", "fr"),
            ("2.5 Millionen", "de"),
            ("1 500 millions", "fr"),
        ] {
            assert_eq!(read(text, lang), text, "{lang} {text:?}");
        }
    }

    #[test]
    fn range_with_the_scale_word_said_twice_keeps_its_figures() {
        for (text, lang) in [
            ("entre 2 millones y 3 millones", "es"),
            ("2 millions et 3 millions", "fr"),
            ("zwischen 2 Millionen und 3 Millionen", "de"),
            ("tussen 2 miljoen en 3 miljoen", "nl"),
        ] {
            let read = read(text, lang);
            assert!(!read.contains("2000003"), "{lang} {text:?} -> {read:?}");
        }
        // The first count joins its scale word, the second stays apart.
        assert_eq!(read("2 mila 2 mila", "it"), "2000 2 1000");
        assert_eq!(read("in 2 mil e 5 mil", "pt"), "in 2000 e 5 1000");
    }

    #[test]
    fn figure_joins_only_the_scale_word_right_after_it() {
        for (text, lang, expected) in [
            ("72 mille", "fr", "72000"),
            ("25 mila", "it", "25000"),
            ("25 mil", "es", "25000"),
            ("10 thousand", "en", "10000"),
            ("72 Tausend", "de", "72000"),
            ("72 tusind", "da", "72000"),
        ] {
            assert_eq!(read(text, lang), expected, "{lang} {text:?}");
        }
    }

    #[test]
    fn two_figures_never_multiply() {
        for lang in ["fr", "it", "es", "de", "en", "da"] {
            for text in ["72 500", "72 1000", "70 72", "2 1000000", "100 1000"] {
                assert_eq!(read(text, lang), text, "{lang} {text:?}");
            }
        }
        assert_eq!(read("deux numéros 70 72", "fr"), "2 numéros 70 72");
    }

    #[test]
    fn punctuation_or_a_word_between_never_multiplies() {
        assert_eq!(read("72, mille", "fr"), read_masked("72, mille", "fr"));
        assert_eq!(read("72 et mille", "fr"), read_masked("72 et mille", "fr"));
        assert_eq!(read("72 e mila", "it"), read_masked("72 e mila", "it"));
    }

    #[test]
    fn a_spoken_number_with_its_scale_word_reads_as_before() {
        assert_eq!(read("soixante-douze mille cinq cents", "fr"), "72500");
    }

    #[test]
    fn figure_after_a_sentence_end_joins() {
        assert_eq!(
            read("Ho 3 figli. 25 mila euro", "it"),
            "Ho 3 figli. 25000 euro"
        );
    }

    #[test]
    fn figure_before_a_noun_stays() {
        for (text, lang) in [
            ("nel 2024 persone", "it"),
            ("25 euro", "it"),
            ("3 personnes", "fr"),
        ] {
            assert_eq!(read(text, lang), text, "{lang} {text:?}");
        }
    }
}
