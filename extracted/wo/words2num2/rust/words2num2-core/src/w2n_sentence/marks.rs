//! Marks that tell two words apart (#12761).
//!
//! [`crate::normalize`] drops every optional diacritic before a lookup, so
//! "trente-deux" and "veintidos" still read. In some languages the mark is
//! a letter of its own, and folding it turns a common word into a number
//! word: hu "őt" (him, her) into "öt" (5) and "hát" (well) into "hat" (6),
//! vi "sau" (after) into "sáu" (6) and "bà" (Mrs) into "ba" (3), tr "uç"
//! (tip) into "üç" (3), pl "piec" (oven) into "pięć" (5), cs "sest" (to sit
//! down) into "šest" (6), sk "pat" (stalemate) into "päť" (5), ca "Déu" (God)
//! into "deu" (10).
//!
//! In those languages a word reads as a number only when its marks are the
//! ones the renderer writes: the sentence walker asks [`spelled_as_number`]
//! before it opens or grows a run on a word. Turkish is often typed without
//! its letters ("saat ucte", "iki yuzden"): there a word written with no mark
//! at all still folds, and only a word that carries marks must carry the
//! number's ("uç" is no "üç", "uc" still is).

use std::collections::{HashMap, HashSet};
use std::sync::{Arc, OnceLock, RwLock};

use num_bigint::BigInt;
use unicode_normalization::UnicodeNormalization;

use crate::constants::{LANG_CA, LANG_CS, LANG_HU, LANG_PL, LANG_SK, LANG_TR, LANG_VI};

/// The languages whose marks are letters: every one has a common word that
/// folds onto a number word (see the module comment). Elsewhere a mark stays
/// optional ("veintidos", "funf").
const MARKED_LANGS: &[&str] = &[
    LANG_HU, LANG_TR, LANG_VI, LANG_PL, LANG_CS, LANG_SK, LANG_CA,
];

/// The marked languages also typed with no mark at all: a word without any
/// still folds there.
const UNMARKED_TYPING_LANGS: &[&str] = &[LANG_TR];

/// The values whose spelling makes the vocabulary: the reverse table's range
/// (`LOOKUP_HI` in lib.rs) and the powers of ten up to 10^18, the scales.
const VOCAB_HI: i64 = 10_001;
const SCALE_EXPONENTS: std::ops::RangeInclusive<u32> = 5..=18;

/// Spellings of a number word the renderer does not write, whose marks still
/// make that number: cs "milión" (the renderer writes "milion"), vi "bẩy" (7,
/// the northern "bảy").
const VARIANT_SPELLINGS: &[(&str, &[&str])] = &[(LANG_CS, &["milión"]), (LANG_VI, &["bẩy"])];

/// The combining dot above: tr "İKİ" decomposes to "i" + this mark, and its
/// lower case "iki" has none.
const DOT_ABOVE: char = '\u{0307}';

/// Every word the renderer writes for a number, keyed by its folded form
/// (as [`crate::normalize`] gives it), with the marked spellings that fold
/// to it.
type Vocab = HashMap<String, HashSet<String>>;

/// `word` lower-cased with every mark kept, composed (NFC) so that a
/// decomposed input meets the renderer's spelling.
fn marked_form(word: &str) -> String {
    let decomposed: String = word.nfkd().collect();
    let mut kept = String::with_capacity(decomposed.len());
    for c in crate::normalize_tail(&decomposed).chars() {
        if c == DOT_ABOVE && kept.ends_with('i') {
            continue;
        }
        kept.push(c);
    }
    kept.nfc().collect::<String>().trim().to_string()
}

/// The pieces of a token or of a rendered number: words split on spaces and
/// hyphens.
fn pieces(text: &str) -> impl Iterator<Item = &str> {
    text.split(|c: char| c.is_whitespace() || c == '-')
        .filter(|p| !p.is_empty())
}

fn build_vocab(key: &str) -> Vocab {
    let mut vocab = Vocab::new();
    let Some(r) = num2words2_core::get_lang_by_key(key) else {
        return vocab;
    };
    let scales = SCALE_EXPONENTS.map(|e| 10i64.pow(e));
    for n in (0..VOCAB_HI).chain(scales) {
        let v = BigInt::from(n);
        for words in [r.to_cardinal(&v), r.to_ordinal(&v)].into_iter().flatten() {
            for piece in pieces(&words) {
                let folded = crate::normalize(piece).trim().to_string();
                if folded.is_empty() || folded.chars().any(|c| c.is_ascii_digit()) {
                    continue;
                }
                vocab.entry(folded).or_default().insert(marked_form(piece));
            }
        }
    }
    let variants = VARIANT_SPELLINGS
        .iter()
        .filter(|(lang, _)| *lang == base(key));
    for word in variants.flat_map(|(_, words)| words.iter()) {
        vocab
            .entry(crate::normalize(word).trim().to_string())
            .or_default()
            .insert(marked_form(word));
    }
    vocab
}

fn base(key: &str) -> &str {
    key.split(['_', '-']).next().unwrap_or(key)
}

fn vocab(key: &str) -> Option<Arc<Vocab>> {
    if !MARKED_LANGS.contains(&base(key)) {
        return None;
    }
    static CACHE: OnceLock<RwLock<HashMap<String, Arc<Vocab>>>> = OnceLock::new();
    let cache = CACHE.get_or_init(Default::default);
    if let Some(v) = cache.read().ok().and_then(|m| m.get(key).cloned()) {
        return Some(v);
    }
    let v = Arc::new(build_vocab(key));
    if let Ok(mut m) = cache.write() {
        m.insert(key.to_string(), v.clone());
    }
    Some(v)
}

/// May `token` (as written) be read as a number word of `key` (the
/// num2words2 key), as far as its marks go? False only when one of its
/// pieces folds onto a word the renderer writes but carries other marks:
/// hu "őt", vi "sau", tr "uç". A word the renderer never writes (an alias,
/// an inflected form) is left to the rest of the walker.
pub(super) fn spelled_as_number(key: &str, token: &str) -> bool {
    let Some(vocab) = vocab(key) else {
        return true;
    };
    let unmarked_ok = UNMARKED_TYPING_LANGS.contains(&base(key));
    pieces(token).all(|piece| {
        let folded = crate::normalize(piece);
        let folded = folded.trim();
        let marked = marked_form(piece);
        vocab.get(folded).is_none_or(|spellings| {
            spellings.contains(&marked) || (unmarked_ok && marked == folded)
        })
    })
}

#[cfg(test)]
mod tests {
    use crate::w2n_sentence::words2num_sentence;

    fn s(t: &str, l: &str) -> String {
        words2num_sentence(t, l, "cardinal", false).unwrap()
    }

    /// #12761: hu "őt" (him, her) is no "öt" (5), the call replayed on Next.
    #[test]
    fn hu_ot_stays_a_word_issue_12761() {
        assert_eq!(
            s("hogy hiszel Istenben, és őt mindenek fölé helyezted", "hu"),
            "hogy hiszel Istenben, és őt mindenek fölé helyezted"
        );
        assert_eq!(s("akik őt tisztelik", "hu"), "akik őt tisztelik");
        assert_eq!(
            s("nem szégyelled őt, kérlek", "hu"),
            "nem szégyelled őt, kérlek"
        );
        assert_eq!(s("látta őt", "hu"), "látta őt");
        assert_eq!(s("Őt látta", "hu"), "Őt látta");
    }

    /// #12761: hu "hát" (well) is no "hat" (6): a long vowel is a letter too.
    #[test]
    fn hu_hat_with_long_vowel_stays_a_word_issue_12761() {
        assert_eq!(s("hát persze", "hu"), "hát persze");
        assert_eq!(s("Hát, nem tudom", "hu"), "Hát, nem tudom");
    }

    /// The numbers written with their marks still read, in any case and
    /// whether the marks come composed or decomposed.
    #[test]
    fn hu_marked_numbers_still_read_issue_12761() {
        assert_eq!(s("öt alma", "hu"), "5 alma");
        assert_eq!(s("Öt alma", "hu"), "5 alma");
        assert_eq!(s("o\u{308}t alma", "hu"), "5 alma");
        assert_eq!(s("hat ember", "hu"), "6 ember");
        assert_eq!(s("tíz ember", "hu"), "10 ember");
        assert_eq!(s("ezt meg kettő", "hu"), "ezt meg 2");
        assert_eq!(s("huszonöt ember", "hu"), "25 ember");
        assert_eq!(s("háromszáz", "hu"), "300");
    }

    /// hu "hét" is 7 and the week: alone or after a count it is the week,
    /// with another number word it is 7.
    #[test]
    fn hu_het_is_the_week_unless_a_number_goes_on_issue_12761() {
        assert_eq!(s("minden hét", "hu"), "minden hét");
        assert_eq!(s("ez a hét nehéz volt", "hu"), "ez a hét nehéz volt");
        assert_eq!(s("egy hét múlva", "hu"), "egy hét múlva");
        assert_eq!(s("két hét", "hu"), "2 hét");
        assert_eq!(s("három hét", "hu"), "3 hét");
        assert_eq!(s("hét ezer", "hu"), "7000");
        assert_eq!(s("száz hét", "hu"), "107");
        assert_eq!(s("hetvenhét", "hu"), "77");
        // A list or a range keeps its 7: the comma parts the numbers.
        assert_eq!(
            s("egy, kettő, három, négy, öt, hat, hét, nyolc", "hu"),
            "1, 2, 3, 4, 5, 6, 7, 8"
        );
        assert_eq!(s("hat, hét ember", "hu"), "6, 7 ember");
    }

    /// vi tones are letters: "sau" (after), "bà" (Mrs), "bay" (fly), "nằm"
    /// (lie), "tâm" (heart), "muối" (salt), "trạm" (station), "bồn tắm"
    /// (bathtub) are no numbers.
    #[test]
    fn vi_tone_marks_tell_words_apart_issue_12761() {
        assert_eq!(s("sau đó tôi đi", "vi"), "sau đó tôi đi");
        assert_eq!(s("bà ấy đến", "vi"), "bà ấy đến");
        assert_eq!(s("chim bay cao", "vi"), "chim bay cao");
        assert_eq!(s("tôi nằm xuống", "vi"), "tôi nằm xuống");
        assert_eq!(s("trái tim và tâm hồn", "vi"), "trái tim và tâm hồn");
        assert_eq!(s("muối và đường", "vi"), "muối và đường");
        assert_eq!(s("trạm xe buýt", "vi"), "trạm xe buýt");
        assert_eq!(s("bồn tắm", "vi"), "bồn tắm");
        // Nor inside a dictated digit string.
        assert_eq!(s("hai ba sau đó", "vi"), "2 3 sau đó");
        assert_eq!(s("bốn năm bay", "vi"), "4 5 bay");
        // The numbers themselves still read.
        assert_eq!(s("sáu người", "vi"), "6 người");
        assert_eq!(s("ba người", "vi"), "3 người");
        assert_eq!(s("bạn bảy tuổi", "vi"), "bạn 7 tuổi");
        assert_eq!(s("hai mươi mốt người", "vi"), "21 người");
        assert_eq!(s("hai mươi lăm người", "vi"), "25 người");
        assert_eq!(s("một trăm người", "vi"), "100 người");
    }

    /// tr "uç" (tip), pl "piec" (oven), cs "sest" (sit down), sk "pat"
    /// (stalemate), ca "Déu" (God).
    #[test]
    fn marks_tell_words_apart_in_tr_pl_cs_sk_ca_issue_12761() {
        assert_eq!(s("kanadı uç noktada", "tr"), "kanadı uç noktada");
        assert_eq!(s("üç elma", "tr"), "3 elma");
        assert_eq!(s("ÜÇ elma", "tr"), "3 elma");
        assert_eq!(s("KIRK elma", "tr"), "40 elma");
        assert_eq!(s("İKİ elma", "tr"), "2 elma");
        // Turkish typed without its letters still reads.
        assert_eq!(s("uc elma", "tr"), "3 elma");
        assert_eq!(s("iki yuz elma", "tr"), "200 elma");
        assert_eq!(s("piec jest gorący", "pl"), "piec jest gorący");
        assert_eq!(s("pięć osób", "pl"), "5 osób");
        assert_eq!(s("sest si", "cs"), "sest si");
        assert_eq!(s("pět lidí", "cs"), "5 lidí");
        assert_eq!(s("pat v šachu", "sk"), "pat v šachu");
        assert_eq!(s("päť ľudí", "sk"), "5 ľudí");
        assert_eq!(s("gràcies a Déu", "ca"), "gràcies a Déu");
        assert_eq!(s("deu persones", "ca"), "10 persones");
        assert_eq!(s("vint-i-dues persones", "ca"), "22 persones");
    }

    /// A variant spelling with its own marks still reads: cs "milión", vi
    /// "bẩy".
    #[test]
    fn variant_spellings_still_read_issue_12761() {
        assert_eq!(s("jeden milión korun", "cs"), "1000000 korun");
        assert_eq!(s("bẩy giờ", "vi"), "7 giờ");
        assert_eq!(s("hai mươi bẩy người", "vi"), "27 người");
    }

    /// In the marked languages but tr, a number typed without its marks is
    /// another word: it stays as written.
    #[test]
    fn unmarked_number_stays_in_marked_languages_issue_12761() {
        assert_eq!(s("ot alma", "hu"), "ot alma");
        assert_eq!(s("sau nguoi", "vi"), "sau nguoi");
        assert_eq!(s("piec osob", "pl"), "piec osob");
    }

    /// Elsewhere a mark stays optional: a number typed without it still reads.
    #[test]
    fn optional_marks_still_fold_elsewhere_issue_12761() {
        assert_eq!(s("veintidos", "es"), "22");
        assert_eq!(s("funf", "de"), "5");
        assert_eq!(s("ventitre", "it"), "23");
    }
}
