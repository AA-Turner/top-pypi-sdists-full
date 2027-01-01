//! Number words that mean something else in a set phrase stay in words, as
//! gladia-4 keeps them (#7257): es "una vez" (once), fi "yhdessä"
//! (together), vi "Nam" ("Việt Nam", the number is "năm"), ro "mii" with no
//! count before it ("mii de oameni", thousands of people), ar "واحد من" (one
//! of). The walk reads the text around them as before.

use crate::constants::{
    AR_OF, AR_ONE, ES_ONCE_ONE, ES_ONCE_TIME, FI_INESSIVE_ENDINGS, FI_TOGETHER, LANG_AR, LANG_ES,
    LANG_FI, LANG_RO, LANG_VI, RO_COUNT_REACH, RO_THOUSANDS_PLURAL, VI_SOUTH, VI_THOUSANDS,
    VI_YEAR, VI_YEAR_DEIXIS, VI_YEAR_FIGURE_DIGITS, VI_YEAR_THOUSANDS_MAX,
};

/// Is `c` a letter or digit of a word, its combining marks included (the
/// breve of an NFD "două" belongs to the word, #12605)?
fn in_word(c: char) -> bool {
    c.is_alphanumeric() || unicode_normalization::char::is_combining_mark(c)
}

/// The word without the marks around it.
fn core(token: &str) -> &str {
    token.trim_matches(|c: char| !in_word(c))
}

/// Does a mark end `token` ("vez." ends its clause)?
fn marked(token: &str) -> bool {
    token.ends_with(|c: char| !in_word(c))
}

/// Is `token` a number, said or written ("dos", "2")?
fn is_number(lang: &str, token: &str) -> bool {
    let word = core(token);
    !word.is_empty()
        && (word.chars().all(|c| c.is_ascii_digit())
            || super::words2num(word, lang, crate::constants::TO_CARDINAL).is_ok())
}

/// Is the word at `i` an idiom's number word in `lang`?
fn kept(lang: &str, toks: &[(usize, &str)], i: usize) -> bool {
    let word = core(toks[i].1);
    let norm = crate::normalize(word);
    let next = toks.get(i + 1).map(|t| t.1).filter(|_| !marked(toks[i].1));
    match lang {
        LANG_ES => {
            norm == ES_ONCE_ONE && next.is_some_and(|n| crate::normalize(core(n)) == ES_ONCE_TIME)
        }
        LANG_FI => {
            word.to_lowercase() == FI_TOGETHER
                && !next.is_some_and(|n| {
                    let n = core(n).to_lowercase();
                    FI_INESSIVE_ENDINGS.iter().any(|e| n.ends_with(e))
                })
        }
        // "năm" normalises to "nam" too: only the word written without its
        // breve is the south.
        LANG_VI => {
            let lower = word.to_lowercase();
            lower == VI_SOUTH || lower == VI_YEAR && vi_year_word(lang, toks, i, next)
        }
        // A count before it, also behind "de" ("douăzeci de mii"), makes
        // it the scale word; a count of two words too ("o sută de mii",
        // #12604).
        LANG_RO => {
            norm == RO_THOUSANDS_PLURAL
                && !(1..=RO_COUNT_REACH).any(|k| {
                    i >= k
                        && !marked(toks[i - k].1)
                        && (is_number(lang, toks[i - k].1)
                            || (i > k
                                && !marked(toks[i - k - 1].1)
                                && is_number(
                                    lang,
                                    &format!("{} {}", core(toks[i - k - 1].1), core(toks[i - k].1)),
                                )))
                })
        }
        LANG_AR => word == AR_ONE && next.is_some_and(|n| core(n) == AR_OF),
        _ => false,
    }
}

/// Is vi "năm" at `i` the year word, not five (#12593)? Before a year said
/// in words ("năm hai nghìn hai mươi bốn": one digit, then "nghìn") or in four
/// figures ("năm 2024"), or in "năm nay" / "năm ngoái" / "năm mới". Not
/// inside a digit string ("một hai ba bốn năm hai").
fn vi_year_word(lang: &str, toks: &[(usize, &str)], i: usize, next: Option<&str>) -> bool {
    let Some(next) = next else {
        return false;
    };
    if i > 0 && !marked(toks[i - 1].1) && is_number(lang, toks[i - 1].1) {
        return false;
    }
    let after = core(next).to_lowercase();
    if VI_YEAR_DEIXIS.contains(&after.as_str()) {
        return true;
    }
    if after.len() == VI_YEAR_FIGURE_DIGITS && after.chars().all(|c| c.is_ascii_digit()) {
        return true;
    }
    !marked(next)
        && matches!(
            super::words2num(core(next), lang, crate::constants::TO_CARDINAL),
            Ok(crate::w2n_lang_en::W2nValue::Int(v)) if v >= 1.into() && v <= VI_YEAR_THOUSANDS_MAX.into()
        )
        && toks
            .get(i + 2)
            .is_some_and(|t| VI_THOUSANDS.contains(&core(t.1).to_lowercase().as_str()))
}

/// The byte spans of the idioms' number words of `sentence`, in order.
pub(super) fn idiom_spans(sentence: &str, lang: &str) -> Vec<(usize, usize)> {
    let lang = lang.split(['_', '-']).next().unwrap_or(lang);
    if !matches!(lang, LANG_ES | LANG_FI | LANG_VI | LANG_RO | LANG_AR) {
        return Vec::new();
    }
    // Every whitespace separates words, as in the walk: a tab, a line break
    // or a no-break space before the count (#12605).
    let mut toks: Vec<(usize, &str)> = Vec::new();
    let mut start: Option<usize> = None;
    for (at, c) in sentence.char_indices() {
        match (c.is_whitespace(), start) {
            (true, Some(s)) => {
                toks.push((s, &sentence[s..at]));
                start = None;
            }
            (false, None) => start = Some(at),
            _ => {}
        }
    }
    if let Some(s) = start {
        toks.push((s, &sentence[s..]));
    }
    (0..toks.len())
        .filter(|&i| kept(lang, &toks, i))
        .map(|i| {
            let (start, tok) = toks[i];
            let lead = tok.len() - tok.trim_start_matches(|c: char| !in_word(c)).len();
            (start + lead, start + lead + core(tok).len())
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use crate::w2n_sentence::words2num_sentence;

    fn read(text: &str, lang: &str) -> String {
        words2num_sentence(text, lang, "cardinal", false).unwrap()
    }

    #[test]
    fn an_idiom_s_number_word_stays_7257() {
        assert_eq!(read("pagué cien una vez", "es"), "pagué 100 una vez");
        assert_eq!(read("olemme yhdessä", "fi"), "olemme yhdessä");
        assert_eq!(read("Tôi đi Việt Nam", "vi"), "Tôi đi Việt Nam");
        assert_eq!(
            read("Au venit mii de oameni.", "ro"),
            "Au venit mii de oameni."
        );
        assert_eq!(read("جاء واحد من الطلاب", "ar"), "جاء واحد من الطلاب");
    }

    #[test]
    fn the_same_words_as_numbers_are_read_7257() {
        assert_eq!(read("una casa y dos coches", "es"), "una casa y 2 coches");
        assert_eq!(read("două mii de oameni", "ro"), "2000 de oameni");
        assert_eq!(read("douăzeci de mii de lei", "ro"), "20000 de lei");
        assert_eq!(read("năm người", "vi"), "5 người");
        // fi: an inessive word after it makes "yhdessä" the number ("in one
        // day"), which the walk writes with its case ending.
        assert_eq!(read("yhdessä päivässä", "fi"), "1:ssä päivässä");
        // ro: "mii" right after a counted number is the thousands.
        assert_eq!(read("trei mii de lei", "ro"), "3000 de lei");
    }
}
