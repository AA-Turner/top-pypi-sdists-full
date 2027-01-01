//! ru clock times (#5709). A time is read only with its marker, never from two bare
//! numbers ("в пять тридцать" may be a price):
//!
//! | spoken | written |
//! |---|---|
//! | в пять тридцать утра | в 5:30 утра |
//! | в пять часов тридцать минут | в 5:30 |
//! | в половине шестого | в 5:30 |
//! | без пятнадцати шесть / без четверти шесть | 5:45 |
//! | без четверти час | 12:45 |
//!
//! An hour alone ("в пять утра", "пять часов работы") is left to the walk.

use super::{clock, number, number_at, ordinal, word, Span, Tok};

pub(super) const LANG: &str = crate::constants::LANG_RU;
/// The words one of the spans needs: a sentence without any is not walked.
pub(super) const KEYS: &[&str] = &[
    "утра",
    "дня",
    "вечера",
    "ночи",
    "час",
    "минут",
    "половин",
    "без",
];
/// The prepositions a clock time follows ("в пять", "к шести", "около семи").
const CUES: &[&str] = &["в", "во", "к", "ко", "около", "до", "после", "с", "со"];
/// The parts of the day after a time: they mark it and stay after it.
const DAY_PARTS: &[&str] = &["утра", "дня", "вечера", "ночи"];
const HOUR_WORDS: &[&str] = &["час", "часа", "часов"];
const MINUTE_WORDS: &[&str] = &["минут", "минуты", "минута", "минуту"];
const HALF: &str = "половине";
const WITHOUT: &str = "без";
/// "без четверти шесть": a quarter to.
const QUARTER_GENITIVE: &str = "четверти";
/// One o'clock is spoken as the hour word alone: "без четверти час" (12:45).
const ONE_OCLOCK: &str = "час";
const QUARTER: i64 = 15;
const HALF_HOUR: i64 = 30;
const LAST_HOUR: i64 = 23;
const LAST_MINUTE: i64 = 59;
const HOURS_ON_DIAL: i64 = 12;

fn is_in(list: &[&str], w: Option<&str>) -> bool {
    w.is_some_and(|w| list.contains(&w))
}

pub(super) fn span(toks: &[Tok], i: usize) -> Option<Span> {
    let cue = word(toks, i)?;
    if CUES.contains(&cue) && toks[i].trail.is_empty() {
        if let Some(s) = half_past(toks, i) {
            return Some(s);
        }
        return hour_minutes(toks, i);
    }
    if cue == WITHOUT && toks[i].trail.is_empty() {
        return to_the_hour(toks, i);
    }
    None
}

/// "в пять [часов] тридцать [минут] [утра]": the hour, then minutes marked by the
/// hour word, the minute word or a part of the day.
fn hour_minutes(toks: &[Tok], i: usize) -> Option<Span> {
    // The longest number at `i + 1`, an hour only when it is one: "в двадцать пять
    // минут" is a count (25), never 20 and "пять" read as 20:05.
    let (h, n) = number_at(LANG, toks, i + 1, 0..=i64::MAX)?;
    if h > LAST_HOUR {
        return None;
    }
    let mut k = i + 1 + n;
    let hour_word = toks[k - 1].trail.is_empty() && is_in(HOUR_WORDS, word(toks, k));
    if hour_word {
        k += 1;
    }
    if !toks[k - 1].trail.is_empty() {
        return None;
    }
    let (mm, m) = number_at(LANG, toks, k, 1..=LAST_MINUTE)?;
    k += m;
    let minute_word = toks[k - 1].trail.is_empty() && is_in(MINUTE_WORDS, word(toks, k));
    if minute_word {
        k += 1;
    }
    let day_part = toks[k - 1].trail.is_empty() && is_in(DAY_PARTS, word(toks, k));
    if !(hour_word || minute_word || day_part) {
        return None;
    }
    // "в три часа двадцать пятого мая": the tens of an ordinal (a date, a century)
    // are not the minutes.
    if toks[k - 1].trail.is_empty() && word(toks, k).and_then(|w| ordinal(LANG, w)).is_some() {
        return None;
    }
    // "в два часа двадцать человек", "в два часа пять детей ушли": Russian puts a
    // count before a noun of any kind, so minutes marked by the hour word alone end
    // the clause ("в два часа тридцать." / end of sentence); a word after them is
    // the count's noun.
    if !minute_word && !day_part && toks[k - 1].trail.is_empty() && word(toks, k).is_some() {
        return None;
    }
    Some(Span {
        len: k - i,
        text: format!("{} {h}:{mm:02}", toks[i].word),
    })
}

/// "в половине шестого": half past the hour before the one named (an ordinal).
fn half_past(toks: &[Tok], i: usize) -> Option<Span> {
    if word(toks, i + 1) != Some(HALF) || !toks[i + 1].trail.is_empty() {
        return None;
    }
    let h = ordinal(LANG, word(toks, i + 2)?).filter(|h| (1..=HOURS_ON_DIAL).contains(h))?;
    let (h, mm) = clock(h, -HALF_HOUR, HOURS_ON_DIAL);
    let h = if h == 0 { HOURS_ON_DIAL } else { h };
    Some(Span {
        len: 3,
        text: format!("{} {h}:{mm:02}", toks[i].word),
    })
}

/// "без пятнадцати [минут] шесть": the minutes before the hour named.
fn to_the_hour(toks: &[Tok], i: usize) -> Option<Span> {
    if word(toks, i + 1) == Some(QUARTER_GENITIVE) {
        return to_hour_after(toks, i, QUARTER, 1, false);
    }
    // The longest minutes first, then shorter ones: "без двадцати девять" is
    // 20 minutes to nine, not 29 minutes and no hour (#12582). A shorter
    // reading takes the hour only as a clock says it, in the nominative:
    // "без двадцати пяти рублей" is 25 roubles short, no 4:40.
    let (_, longest) = number_at(LANG, toks, i + 1, 1..=HALF_HOUR)?;
    (1..=longest).rev().find_map(|len| {
        let (m, n) = number_at(LANG, &toks[..i + 1 + len], i + 1, 1..=HALF_HOUR)?;
        to_hour_after(toks, i, m, n, len < longest)
    })
}

/// The span of `m` minutes said in `n` words after "без" at `i`, then the
/// hour named; with `nominative`, only as the renderer spells the hour.
fn to_hour_after(toks: &[Tok], i: usize, m: i64, n: usize, nominative: bool) -> Option<Span> {
    let mut k = i + 1 + n;
    if toks[k - 1].trail.is_empty() && is_in(MINUTE_WORDS, word(toks, k)) {
        k += 1;
    }
    if !toks[k - 1].trail.is_empty() {
        return None;
    }
    let named = word(toks, k)?;
    let h = if named == ONE_OCLOCK {
        1
    } else {
        number(LANG, &[named]).filter(|h| (1..=HOURS_ON_DIAL).contains(h))?
    };
    if nominative && named != ONE_OCLOCK && !renders_as(h, named) {
        return None;
    }
    let (h, mm) = clock(h, -m, HOURS_ON_DIAL);
    let h = if h == 0 { HOURS_ON_DIAL } else { h };
    Some(Span {
        len: k + 1 - i,
        text: format!("{h}:{mm:02}"),
    })
}

/// `word` is the renderer's own spelling of `n` (the nominative "пять", not
/// the genitive "пяти").
fn renders_as(n: i64, word: &str) -> bool {
    num2words2_core::get_lang_by_key(LANG)
        .and_then(|l| l.to_cardinal(&num_bigint::BigInt::from(n)).ok())
        .is_some_and(|r| crate::normalize(&r) == crate::normalize(word))
}
