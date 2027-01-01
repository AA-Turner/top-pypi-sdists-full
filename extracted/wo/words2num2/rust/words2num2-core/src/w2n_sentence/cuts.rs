//! Two numbers said back to back stay two, where the walk would join them
//! (#7257, gladia-4's adjacent numbers): es "tres mil cuatro mil personas" is
//! "3000 4000 personas", not 3004 and 1000; de "zwanzig dreißig Euro" is "20
//! 30 Euro", not the year 2030. Each cut is a point where the text is walked
//! in two pieces.

use super::rstrip_punct;
use crate::constants::{
    CUT_COUNT_MAX_WORDS, CUT_HUNDRED, CUT_MIN_SCALE, CUT_PAIR_LANGS, CUT_PAIR_MAX, CUT_PAIR_MIN,
    CUT_SCALE_LANGS, TO_CARDINAL,
};
use crate::w2n_lang_en::W2nValue;

/// The value of a number word (no figure, no mark), when it reads alone.
fn value(lang: &str, tok: &str) -> Option<i64> {
    let word = rstrip_punct(tok);
    if word.is_empty() || !word.chars().all(|c| c.is_alphabetic() || c == '-') {
        return None;
    }
    match super::words2num(word, lang, TO_CARDINAL).ok()? {
        W2nValue::Int(v) => i64::try_from(v).ok(),
        _ => None,
    }
}

fn marked(tok: &str) -> bool {
    rstrip_punct(tok).len() != tok.len()
}

/// Is `tok` a currency of `lang` ("Euro")? Units stay out: "twenty thirty
/// hours" is a clock time.
fn currency(lang: &str, tok: &str) -> bool {
    crate::w2n_currency::is_currency_word(lang, &crate::normalize(rstrip_punct(tok)))
}

/// The byte offsets where `sentence` is cut, as empty spans.
pub(super) fn number_cuts(sentence: &str, lang: &str) -> Vec<(usize, usize)> {
    let base = lang.split(['_', '-']).next().unwrap_or(lang);
    let scales = CUT_SCALE_LANGS.contains(&base);
    let pairs = CUT_PAIR_LANGS.contains(&base);
    // The language first: no other language parses a word here.
    if !scales && !pairs {
        return Vec::new();
    }
    let mut toks: Vec<(usize, &str)> = Vec::new();
    let mut at = 0;
    for tok in sentence.split(' ') {
        if !tok.is_empty() {
            toks.push((at, tok));
        }
        at += tok.len() + 1;
    }
    // A cut needs a scale word (a table lookup) or a currency: most sentences
    // have neither and parse nothing here.
    let scales = scales
        && toks.iter().any(|(_, t)| {
            crate::is_scale_word_of(lang, &crate::normalize(rstrip_punct(t)), CUT_MIN_SCALE)
        });
    let pairs = pairs && toks.iter().any(|(_, t)| currency(lang, t));
    if !scales && !pairs {
        return Vec::new();
    }
    // Each word parsed once.
    let values: Vec<Option<i64>> = toks.iter().map(|(_, t)| value(lang, t)).collect();
    let is_scale = |v: Option<i64>| v.filter(|&v| v >= CUT_MIN_SCALE && crate::is_power_of_ten(v));
    let mut cuts = Vec::new();
    for (k, &(_, tok)) in toks.iter().enumerate() {
        if marked(tok) {
            continue;
        }
        // "tres mil | cuatro mil": a count, then the same scale again. A
        // larger one goes on the number ("tres mil quinientos millones" is
        // 3.5 billion, the long scale).
        if let Some(first) = is_scale(values[k]).filter(|_| scales) {
            let counts = (k + 1..toks.len())
                .take(CUT_COUNT_MAX_WORDS)
                .take_while(|&j| {
                    !marked(toks[j].1) && values[j].is_some() && is_scale(values[j]).is_none()
                })
                .count();
            if counts > 0 && is_scale(*values.get(k + 1 + counts).unwrap_or(&None)) == Some(first) {
                // Before the count that multiplies the repeated scale: the
                // counts before it end the first number ("dos mil diez | dos
                // mil once").
                // A hundred word keeps the count it multiplies ("mille | deux
                // cents mille").
                let mut c = k + counts;
                while c > k + 1 && values[c] == Some(CUT_HUNDRED) {
                    c -= 1;
                }
                let at = toks[c].0;
                cuts.push((at, at));
            }
            continue;
        }
        // "zwanzig | dreißig Euro": two round tens before a currency. Any
        // other pair is a spoken price ("zwölf fünfzig Euro" = 12.50).
        let pair = |j: usize| {
            values[j].is_some_and(|v| {
                (CUT_PAIR_MIN..=CUT_PAIR_MAX).contains(&v) && v % CUT_PAIR_MIN == 0
            })
        };
        if pairs
            && pair(k)
            && k + 1 < toks.len()
            && !marked(toks[k + 1].1)
            && pair(k + 1)
            && toks.get(k + 2).is_some_and(|(_, t)| currency(lang, t))
            && (k == 0 || values[k - 1].is_none())
        {
            let at = toks[k + 1].0;
            cuts.push((at, at));
        }
    }
    cuts
}

#[cfg(test)]
mod tests {
    use crate::w2n_sentence::words2num_sentence;

    fn read(text: &str, lang: &str) -> String {
        words2num_sentence(text, lang, "cardinal", false).unwrap()
    }

    #[test]
    fn back_to_back_numbers_stay_two_7257() {
        assert_eq!(
            read("tres mil cuatro mil personas", "es"),
            "3000 4000 personas"
        );
        assert_eq!(read("zwanzig dreißig Euro", "de"), "20 30 Euro");
        assert_eq!(read("dos mil diez dos mil once", "es"), "2010 2011");
        assert_eq!(read("tres mil quinientos cuatro mil", "es"), "3500 4000");
        assert_eq!(read("mille deux cents mille", "fr"), "1000 200000");
    }

    #[test]
    fn one_number_stays_one_7257() {
        assert_eq!(read("dos millones tres mil", "es"), "2003000");
        assert_eq!(read("neunzehn vierundachtzig", "de"), "1984");
        assert_eq!(read("zwei tausend drei hundert Euro", "de"), "2300 Euro");
        // The long scale: thousands of millions are one number.
        assert_eq!(
            read("tres mil quinientos millones de euros", "es"),
            read("tres mil quinientos millones", "es") + " de euros"
        );
        // A number word before the pair, four counts between two scales.
        // (the walk's own reading: "hundert zwanzig" is one number, no cut).
        assert_eq!(read("hundert zwanzig dreißig Euro", "de"), "120 30 Euro");
        assert!(!read("tres mil cuatro cinco seis siete mil", "es").starts_with("3000 "));
        // A spoken price stays one amount: en takes no pair cut
        // (`spoken_price_tests::units_then_cents_before_the_unit`).
        assert_eq!(
            read("twenty thirty hours", "en"),
            read("twenty thirty", "en") + " hours"
        );
    }
}

#[cfg(test)]
mod year_tests {
    use crate::w2n_sentence::words2num_sentence;

    #[test]
    fn whole_thousands_and_a_written_number_are_one_year_7257() {
        let read = |t: &str| words2num_sentence(t, "en", "cardinal", false).unwrap();
        assert_eq!(read("eleventh 2000 and twelve"), "11th 2012");
        assert_eq!(read("10000 and twelve"), "10000 and 12");
        assert_eq!(read("2000 and the rest"), "2000 and the rest");
        // A count after "and" is no year's tail.
        assert_eq!(
            read("He left in 2000 and two years later"),
            "He left in 2000 and 2 years later"
        );
        assert_eq!(
            read("we sold 3000 and one more"),
            "we sold 3000 and one more"
        );
        assert_eq!(read("in 2000 and twelve, we moved"), "in 2012, we moved");
    }
}
