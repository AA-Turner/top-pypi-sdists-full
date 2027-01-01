//! A regnal name said in words keeps its ordinal in words (#7257, gladia-4's
//! regnal rule): en "Henry the Fifth", "Louis the Fourteenth", de "Ludwig der
//! Vierzehnte", "unter Karl dem Fünften". A transcript never writes "Henry the
//! 5th", so the walk leaves the ordinal as it was said.
//!
//! A regnal span is a capitalised name, one of the language's articles, then
//! a capitalised ordinal word. A capitalised word that opens a clause ("On the
//! Fifth of May", "Am Fünften") is no name, and a lower-case ordinal ("Henry
//! the fifth time") is no regnal number: both are read as before. Romanian's
//! "Carol al doilea" is kept by its own article rule (`ro_forms`).
//!
//! es, pt, fr, it and fi say the number right after the name, without an
//! article and in lower case ("Felipe sexto", "Louis quatorze", "Kaarle
//! kahdestoista"): there the name must be one rulers bore, and the number
//! after it an ordinal, or in es and fr a small cardinal ending its clause
//! (an amount after a name, "Carlos cuarenta euros", is read).

use crate::constants::{
    AR_DEFINITE_ARTICLE, AR_REGNAL_NAMES, DE_REGNAL_ARTICLES, DE_REGNAL_NOT_NAMES,
    EN_REGNAL_ARTICLES, EN_REGNAL_NOT_NAMES, ES_REGNAL_NAMES, FI_REGNAL_NAMES, FR_REGNAL_NAMES,
    IT_REGNAL_NAMES, LANG_AR, LANG_DA, LANG_DE, LANG_DK, LANG_EN, LANG_ES, LANG_FI, LANG_FR,
    LANG_IT, LANG_NB, LANG_NL, LANG_NN, LANG_NO, LANG_PT, LANG_SV, NL_REGNAL_ARTICLES,
    NL_REGNAL_NOT_NAMES, NORDIC_REGNAL_ARTICLES, NORDIC_REGNAL_NAMES, PT_REGNAL_NAMES,
    REGNAL_CARDINAL_MAX,
};

/// The languages that say a ruler's number as a cardinal ("Alfonso trece",
/// "Louis quatorze"); the others use an ordinal ("Vittorio Emanuele terzo").
const CARDINAL_RULER_LANGS: &[&str] = &[LANG_ES, LANG_FR];
/// The ten that makes an Arabic ordinal a teen ("الرابع عشر").
const AR_TEN: i64 = 10;

/// The given names of rulers of a language that says the number right after
/// the name, or `None`.
fn ruler_names(lang: &str) -> Option<&'static str> {
    match lang.split(['_', '-']).next().unwrap_or(lang) {
        LANG_ES => Some(ES_REGNAL_NAMES),
        LANG_PT => Some(PT_REGNAL_NAMES),
        LANG_FR => Some(FR_REGNAL_NAMES),
        LANG_IT => Some(IT_REGNAL_NAMES),
        LANG_FI => Some(FI_REGNAL_NAMES),
        LANG_AR => Some(AR_REGNAL_NAMES),
        _ => None,
    }
}

/// The value of `word` (lower case, as said after a ruler's name) read as
/// an ordinal (`ordinal`) or a cardinal of `lang`: "sexto", "trece".
fn value(lang: &str, word: &str, ordinal: bool) -> Option<i64> {
    if word.is_empty() || !word.chars().all(|c| c.is_alphabetic() || c == '-') || capitalised(word)
    {
        return None;
    }
    crate::lookup(lang, &crate::normalize(word), ordinal, &[])
        .ok()
        .flatten()
}

/// The span of the number said right after the ruler's name `toks[i - 1]`,
/// at `toks[i]`: an ordinal ("Felipe sexto", "Vittorio Emanuele terzo"), or,
/// in es and fr, a small cardinal that ends its clause ("Alfonso trece",
/// "sous Louis quatorze, la France"). Any other number after a name is an
/// amount ("le di a Carlos cuarenta euros") and is read.
fn ruler_number(lang: &str, toks: &[(usize, &str)], i: usize) -> Option<(usize, usize)> {
    let (start, tok) = *toks.get(i)?;
    let word = core(tok);
    // A mark before it ends the name ("Louis, quatorze ans").
    if !tok.starts_with(word) {
        return None;
    }
    let ends_clause = i + 1 == toks.len() || tok.len() > word.len();
    if base(lang) == LANG_AR {
        return ar_ruler_number(lang, toks, i);
    }
    let ordinal = value(lang, word, true).is_some() && value(lang, word, false).is_none();
    let cardinal = || {
        CARDINAL_RULER_LANGS.contains(&base(lang))
            && ends_clause
            && value(lang, word, false).is_some_and(|v| v <= REGNAL_CARDINAL_MAX)
    };
    if cardinal() {
        return Some((start, start + word.len()));
    }
    if !ordinal {
        return None;
    }
    // A two-word ordinal ("décimo tercero", "Luís décimo quarto") is kept
    // whole: each word is an ordinal, with no mark between them.
    let ordinal_only = |w: &str| value(lang, w, true).is_some() && value(lang, w, false).is_none();
    let mut end = (i, start + word.len());
    while let Some(&(next_start, next)) = toks.get(end.0 + 1) {
        let (_, prev) = toks[end.0];
        let w = core(next);
        if prev.len() != core(prev).len() || !next.starts_with(w) || !ordinal_only(w) {
            break;
        }
        end = (end.0 + 1, next_start + w.len());
    }
    Some((start, end.1))
}

/// ar: the ordinal opens with its article, which the tables do not hold
/// ("الرابع"), and the teens add the ten ("الرابع عشر", 14th).
fn ar_ruler_number(lang: &str, toks: &[(usize, &str)], i: usize) -> Option<(usize, usize)> {
    let (start, tok) = toks[i];
    let word = core(tok);
    let bare = word.strip_prefix(AR_DEFINITE_ARTICLE)?;
    value(lang, bare, true)?;
    let mut end = start + word.len();
    if let Some(&(ten_start, ten)) = toks.get(i + 1).filter(|_| tok.len() == word.len()) {
        if ten.starts_with(core(ten)) && value(lang, core(ten), false) == Some(AR_TEN) {
            end = ten_start + core(ten).len();
        }
    }
    Some((start, end))
}

fn base(lang: &str) -> &str {
    lang.split(['_', '-']).next().unwrap_or(lang)
}

/// The spans of the numbers said right after a ruler's name ("Felipe sexto").
fn named_spans(toks: &[(usize, &str)], lang: &str) -> Vec<(usize, usize)> {
    let Some(names) = ruler_names(lang) else {
        return Vec::new();
    };
    let mut spans = Vec::new();
    for (i, &(_, name)) in toks.iter().enumerate() {
        // A script without case (ar) has no capital to look for.
        let cased = core(name)
            .chars()
            .any(|c| c.is_uppercase() || c.is_lowercase());
        if (cased && !capitalised(core(name))) || name.ends_with(|c: char| !c.is_alphanumeric()) {
            continue;
        }
        let norm = crate::normalize(core(name));
        if names.split(' ').any(|n| n == norm) {
            spans.extend(ruler_number(lang, toks, i + 1));
        }
    }
    spans
}

/// The language's articles and clause openers, or `None` when it has no
/// regnal rule here.
/// The third value says whether the ordinal is capitalised in a ruler's name
/// (en "the Fifth", de "der Fünfte", nl "de Derde"): a lower-case one there is
/// a plain ordinal ("Henry the fifth time"). The Nordic languages write it in
/// lower case ("Harald den femte").
fn rule(lang: &str) -> Option<(&'static str, Names, bool)> {
    match lang.split(['_', '-']).next().unwrap_or(lang) {
        LANG_EN => Some((EN_REGNAL_ARTICLES, Names::Not(EN_REGNAL_NOT_NAMES), true)),
        LANG_DE => Some((DE_REGNAL_ARTICLES, Names::Not(DE_REGNAL_NOT_NAMES), true)),
        LANG_NL => Some((NL_REGNAL_ARTICLES, Names::Not(NL_REGNAL_NOT_NAMES), true)),
        LANG_DA | LANG_DK | LANG_NO | LANG_NB | LANG_NN | LANG_SV => Some((
            NORDIC_REGNAL_ARTICLES,
            Names::Only(NORDIC_REGNAL_NAMES),
            false,
        )),
        _ => None,
    }
}

/// Which capitalised words name a ruler before the article: any but a list
/// (en, de, nl: the ordinal is capitalised too), or only a list (the Nordic
/// languages, whose lower-case ordinal after "den" is also a date's).
#[derive(Clone, Copy)]
enum Names {
    Not(&'static str),
    Only(&'static str),
}

/// The word without the marks around it ("Fifth," -> "Fifth").
fn core(token: &str) -> &str {
    token.trim_matches(|c: char| !c.is_alphanumeric())
}

fn capitalised(word: &str) -> bool {
    word.chars().next().is_some_and(char::is_uppercase)
}

/// Is `word` (capitalised, as said in a name) an ordinal of `lang` and not a
/// cardinal: "Fifth", "Twenty-First", de "Vierzehnte", "Fünften".
fn is_ordinal(lang: &str, word: &str) -> bool {
    if word.is_empty() || word.chars().any(|c| c.is_ascii_digit()) {
        return false;
    }
    let lower = word.to_lowercase();
    if lang.split(['_', '-']).next() == Some(LANG_EN) {
        return lower
            .rsplit('-')
            .next()
            .is_some_and(|w| crate::w2n_lang_en::ordinal_cardinal(w).is_some());
    }
    let norm = crate::normalize(&lower);
    matches!(crate::lookup(lang, &norm, true, &[]), Ok(Some(_)))
        && !matches!(crate::lookup(lang, &norm, false, &[]), Ok(Some(_)))
}

/// The byte spans of the regnal ordinals of `sentence`, in order: each is kept
/// as written, the text around it walked as before.
pub(super) fn regnal_spans(sentence: &str, lang: &str) -> Vec<(usize, usize)> {
    // Each whitespace-separated token with its byte span.
    let mut toks: Vec<(usize, &str)> = Vec::new();
    let mut at = 0;
    for tok in sentence.split(' ') {
        if !tok.is_empty() {
            toks.push((at, tok));
        }
        at += tok.len() + 1;
    }
    let mut spans = named_spans(&toks, lang);
    let Some((articles, names, capital_ordinal)) = rule(lang) else {
        return spans;
    };
    for (k, w) in toks.windows(3).enumerate() {
        let (name, article, (start, ordinal)) = (core(w[0].1), core(w[1].1), w[2]);
        // A month after the ordinal makes it a date ("Hans den femte maj"):
        // no ruler's number is followed by one.
        let month = toks
            .get(k + 3)
            .filter(|_| ordinal.len() == core(ordinal).len())
            .is_some_and(|(_, m)| super::nordic::is_month(lang, Some(core(m))));
        if month {
            continue;
        }
        // A mark after the name or the article ends the phrase ("Henry. The
        // Fifth").
        if w[0].1.ends_with(|c: char| !c.is_alphanumeric())
            || w[1].1.ends_with(|c: char| !c.is_alphanumeric())
        {
            continue;
        }
        let is_name = capitalised(name) && name.chars().all(char::is_alphabetic) && {
            let norm = crate::normalize(name);
            match names {
                Names::Not(list) => !list.split(' ').any(|n| n == norm),
                Names::Only(list) => list.split(' ').any(|n| n == norm),
            }
        };
        let article_norm = crate::normalize(article);
        let is_article = articles.split(' ').any(|a| a == article_norm);
        let word = core(ordinal);
        if is_name
            && is_article
            && (capitalised(word) || !capital_ordinal)
            && is_ordinal(lang, word)
        {
            let lead = ordinal.len()
                - ordinal
                    .trim_start_matches(|c: char| !c.is_alphanumeric())
                    .len();
            spans.push((start + lead, start + lead + word.len()));
        }
    }
    spans.sort_unstable();
    spans
}

#[cfg(test)]
mod tests {
    use super::regnal_spans;

    fn kept<'a>(s: &'a str, lang: &str) -> Vec<&'a str> {
        regnal_spans(s, lang)
            .into_iter()
            .map(|(a, b)| &s[a..b])
            .collect()
    }

    #[test]
    fn a_regnal_ordinal_is_kept_7257() {
        assert_eq!(kept("Henry the Fifth", "en"), ["Fifth"]);
        assert_eq!(kept("Louis the Fourteenth", "en"), ["Fourteenth"]);
        assert_eq!(kept("under Henry the Fifth, war", "en"), ["Fifth"]);
        assert_eq!(kept("Ludwig der Vierzehnte", "de"), ["Vierzehnte"]);
        assert_eq!(kept("Karl der Fünfte", "de"), ["Fünfte"]);
        assert_eq!(kept("unter Karl dem Fünften", "de"), ["Fünften"]);
    }

    #[test]
    fn a_clause_opener_or_a_lower_case_ordinal_is_no_regnal_name_7257() {
        assert!(kept("On the Fifth of May", "en").is_empty());
        assert!(kept("Henry the fifth time", "en").is_empty());
        assert!(kept("Vor dem Fünften Mai", "de").is_empty());
        assert!(kept("Henry. The Fifth", "en").is_empty());
        assert!(kept("Henry the Five", "en").is_empty());
    }

    #[test]
    fn a_month_or_a_weekday_is_no_regnal_name_7257() {
        assert!(kept("June the Fifth twenty twenty", "en").is_empty());
        assert!(kept("We met on Monday the Fifth of June", "en").is_empty());
        assert!(kept("Star Wars day is May the Fourth", "en").is_empty());
        assert!(kept("Wir treffen uns Montag den Fünften Mai", "de").is_empty());
        assert!(kept("seit März dem Zweiten", "de").is_empty());
    }

    fn sentence(text: &str, lang: &str) -> String {
        super::super::words2num_sentence(text, lang, "cardinal", false).unwrap()
    }

    #[test]
    fn the_text_around_a_regnal_name_is_read_7257() {
        assert_eq!(
            sentence("Henry the Fifth had twenty soldiers", "en"),
            "Henry the Fifth had 20 soldiers"
        );
        assert_eq!(
            sentence("Henry the Fifth and Louis the Fourteenth", "en"),
            "Henry the Fifth and Louis the Fourteenth"
        );
        assert_eq!(
            sentence("unter Karl dem Fünften zahlte er zwanzig Euro", "de"),
            "unter Karl dem Fünften zahlte er 20 Euro"
        );
        assert_eq!(
            sentence(
                "Alfonso trece, rey de Castilla, tenía veinte caballos",
                "es"
            ),
            "Alfonso trece, rey de Castilla, tenía 20 caballos"
        );
        assert_eq!(
            sentence("Luis tres mil quinientos veinte euros", "es"),
            "Luis 3520 euros"
        );
    }

    #[test]
    fn a_number_right_after_a_ruler_s_name_is_kept_7257() {
        assert_eq!(kept("Felipe sexto", "es"), ["sexto"]);
        assert_eq!(kept("Alfonso trece", "es"), ["trece"]);
        assert_eq!(kept("João sexto", "pt"), ["sexto"]);
        assert_eq!(kept("Louis quatorze", "fr"), ["quatorze"]);
        assert_eq!(kept("sous Louis quatorze, puis", "fr"), ["quatorze"]);
        assert_eq!(kept("Pio dodicesimo, tre", "it"), ["dodicesimo"]);
        assert_eq!(kept("Vittorio Emanuele terzo", "it"), ["terzo"]);
        assert_eq!(kept("Kaarle kahdestoista", "fi"), ["kahdestoista"]);
    }

    #[test]
    fn a_nordic_or_dutch_ruler_keeps_the_ordinal_after_its_article_7257() {
        assert_eq!(kept("Christian den tiende", "da"), ["tiende"]);
        assert_eq!(kept("Harald den femte", "no"), ["femte"]);
        assert_eq!(kept("Karl den tolfte", "sv"), ["tolfte"]);
        assert_eq!(kept("Willem de Derde", "nl"), ["Derde"]);
        assert!(kept("I den femte måned", "da").is_empty());
        assert!(kept("Maj den femte", "sv").is_empty());
        assert!(kept("Op de Derde dag", "nl").is_empty());
        assert!(kept("Willem de derde keer", "nl").is_empty());
        // Only a ruler's name: a place or a day before "den" names a date.
        assert!(kept("Vi mødes i København den første maj", "da").is_empty());
        assert!(kept("Stockholm den tjugonde maj", "sv").is_empty());
        assert!(kept("På den femte dag", "no").is_empty());
        assert!(kept("Lørdag den femte", "da").is_empty());
        assert_eq!(kept("Håkon den sjette", "no"), ["sjette"]);
        // A month after it: a date after a person's name.
        assert!(kept("Jeg ringer til Hans den femte maj", "da").is_empty());
        assert!(kept("Vi träffar Erik den tjugonde juni", "sv").is_empty());
        // Every code of the Nordic languages.
        assert_eq!(kept("Christian den tiende", "dk"), ["tiende"]);
        assert_eq!(kept("Harald den femte", "nb"), ["femte"]);
        assert_eq!(kept("Harald den femte", "nn"), ["femte"]);
    }

    #[test]
    fn an_arabic_ruler_keeps_the_ordinal_after_its_name_7257() {
        assert_eq!(kept("لويس الرابع عشر", "ar"), ["الرابع عشر"]);
        assert!(kept("لويس أربعة", "ar").is_empty());
        // A name written with its hamza matches the list.
        assert_eq!(kept("ألفونسو الثالث عشر", "ar"), ["الثالث عشر"]);
        // A name off the list, and a mark inside the ordinal.
        assert!(kept("محمد الرابع عشر", "ar").is_empty());
        assert_eq!(kept("لويس الرابع، عشر", "ar"), ["الرابع"]);
    }

    #[test]
    fn another_name_or_a_mark_keeps_the_number_read_7257() {
        assert!(kept("Juan tres veces", "es").is_empty());
        assert!(kept("le di a Carlos cuarenta euros", "es").is_empty());
        assert!(kept("j'ai donné à Charles vingt euros", "fr").is_empty());
        assert!(kept("ho dato a Paolo trenta euro", "it").is_empty());
        assert!(kept("paguei ao João cinquenta reais", "pt").is_empty());
        assert!(kept("Luis tres mil quinientos veinte euros", "es").is_empty());
        assert!(kept("Madrid tres goles", "es").is_empty());
        assert!(kept("Louis, quatorze ans", "fr").is_empty());
        assert!(kept("Henry the Fifth", "fr").is_empty());
        assert!(kept("Felipe sexto", "de").is_empty());
        // A cardinal above the cap, or in a language that says an ordinal.
        assert!(kept("Alfonso cuarenta", "es").is_empty());
        assert!(kept("Louis cinquante.", "fr").is_empty());
        assert!(kept("Vittorio Emanuele tre", "it").is_empty());
    }

    #[test]
    fn a_two_word_ordinal_is_kept_whole_7257() {
        assert_eq!(kept("Alfonso décimo tercero", "es"), ["décimo tercero"]);
        assert_eq!(kept("Luís décimo quarto", "pt"), ["décimo quarto"]);
        // A mark ends the ordinal.
        assert_eq!(kept("Alfonso décimo, tercero", "es"), ["décimo"]);
    }
}
