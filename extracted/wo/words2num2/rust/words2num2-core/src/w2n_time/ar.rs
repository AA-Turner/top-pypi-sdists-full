//! Arabic clock times (#5709), after "الساعة" (the hour): the hour is a feminine
//! ordinal with the article ("الخامسة") or a cardinal ("خمسة").
//!
//! | spoken | written |
//! |---|---|
//! | الساعة الخامسة | الساعة 5 |
//! | الساعة الخامسة والنصف | الساعة 5:30 |
//! | الساعة الخامسة والربع | الساعة 5:15 |
//! | الساعة السادسة إلا ربعا | الساعة 5:45 |
//! | الساعة الخامسة وعشر دقائق | الساعة 5:10 |
//! | الساعة الثامنة وخمس عشرة دقيقة | الساعة 8:15 |
//! | الساعة الواحدة إلا ربعا | الساعة 12:45 |
//!
//! Without the marker it is no time: "ساعة ونصف" (an hour and a half).

use super::{clock, number, ordinal, word, Span, Tok};

pub(super) const LANG: &str = crate::constants::LANG_AR;
pub(super) const KEYS: &[&str] = &["الساعة"];
const MARKER: &str = "الساعة";
const AND_HALF: &str = "والنصف";
const AND_QUARTER: &str = "والربع";
const EXCEPT: &str = "إلا";
const QUARTER_FORMS: &[&str] = &["ربع", "ربعا", "ربعًا"];
/// The conjunction glued to the minutes: "وعشر".
const AND_PREFIX: char = 'و';
const MINUTE_WORDS: &[&str] = &["دقيقة", "دقائق", "دقيقتين"];
/// The parts of the day after a time ("الساعة الثامنة وعشرون مساءً"): they end
/// the minutes as the minute word does, and stay after the time.
const DAY_PARTS: &[&str] = &[
    "صباحا",
    "صباحًا",
    "صباحاً",
    "مساء",
    "مساءً",
    "مساءا",
    "ظهرا",
    "ظهرًا",
    "ظهراً",
    "ليلا",
    "ليلًا",
    "ليلاً",
    "فجرا",
    "فجرًا",
    "فجراً",
];
const QUARTER_MINUTES: i64 = 15;
const HALF_HOUR: i64 = 30;
const LAST_MINUTE: i64 = 59;
const HOURS_ON_DIAL: i64 = 12;

/// The minutes after "و": a cardinal, also in the form it takes before a counted
/// noun ("وعشر دقائق": "عشر" is "عشرة" without its ة).
fn minutes(w: &str) -> Option<i64> {
    number(LANG, &[w]).or_else(|| number(LANG, &[&format!("{w}{TA_MARBUTA}")]))
}

const TA_MARBUTA: char = 'ة';
const TEN: i64 = 10;
const TWENTY: i64 = 20;
/// The ten of the two-word hours 11 and 12, and of the minutes 11..19.
const TEN_WORDS: &[&str] = &["عشرة", "عشر"];
/// The units of the minutes 11 and 12 in their teen forms ("إحدى عشرة",
/// "اثنتا عشرة"), which the cardinal tables only read masculine.
const TEEN_ONE: &[&str] = &["أحد", "إحدى", "احدى"];
const TEEN_TWO: &[&str] = &["اثنا", "اثنتا", "اثني", "اثنتي"];

/// One o'clock, "الساعة الواحدة": the definite one is no ordinal, and the
/// sentence reader keeps it as words (#5709 guards), so the clock reads it here.
const ONE_OCLOCK: &str = "الواحدة";

fn hour(w: &str) -> Option<i64> {
    (w == ONE_OCLOCK)
        .then_some(1)
        // The ordinal 1 is "the first hour" ("الساعة الأولى من الاجتماع"), never
        // one o'clock, which is "الواحدة".
        .or_else(|| ordinal(LANG, w).filter(|&h| h != 1))
        .or_else(|| number(LANG, &[w]))
        .filter(|h| (1..=HOURS_ON_DIAL).contains(h))
}

/// The minutes 11..19 spoken as a unit then a ten ("خمس عشرة"): the cardinal
/// tables read only the masculine teens ("خمسة عشر"), not the form a minute
/// count takes, so the unit is read here and the ten added.
fn teen_minutes(unit: &str, ten: &str) -> Option<i64> {
    if !TEN_WORDS.contains(&ten) {
        return None;
    }
    let u = if TEEN_ONE.contains(&unit) {
        1
    } else if TEEN_TWO.contains(&unit) {
        2
    } else {
        minutes(unit).filter(|u| (3..TEN).contains(u))?
    };
    Some(TEN + u)
}

/// The hour at `k` and how many words it takes: 11 and 12 are two words
/// ("الحادية عشرة", "الثانية عشرة"), never read as their first word (2 o'clock).
fn hour_at(toks: &[Tok], k: usize) -> Option<(i64, usize)> {
    let first = word(toks, k)?;
    match word(toks, k + 1) {
        Some(ten) if TEN_WORDS.contains(&ten) => {
            if !toks[k].trail.is_empty() {
                return None;
            }
            let both = format!("{first} {ten}");
            let h = ordinal(LANG, &both)
                .or_else(|| number(LANG, &[first, ten]))
                .filter(|h| (1..=HOURS_ON_DIAL).contains(h))?;
            Some((h, 2))
        }
        _ => hour(first).map(|h| (h, 1)),
    }
}

/// "الساعة الثامنة وعشرون طالبا": without a minute word, the minutes end the
/// clause; a word after them (`toks[after]`) is the count's noun.
fn count_follows(toks: &[Tok], after: usize, minute_word: bool) -> bool {
    !minute_word
        && toks[after - 1].trail.is_empty()
        && word(toks, after).is_some_and(|w| !DAY_PARTS.contains(&w))
}

pub(super) fn span(toks: &[Tok], i: usize) -> Option<Span> {
    if word(toks, i)? != MARKER || !toks[i].trail.is_empty() {
        return None;
    }
    let (h, n) = hour_at(toks, i + 1)?;
    let lead = format!("{MARKER} ");
    let plain = Span {
        len: 1 + n,
        text: format!("{lead}{h}"),
    };
    // The word after the hour.
    let k = i + 1 + n;
    if !toks[k - 1].trail.is_empty() {
        return Some(plain);
    }
    let Some(next) = word(toks, k) else {
        return Some(plain);
    };
    let (add, extra) = match next {
        AND_HALF => (HALF_HOUR, 1),
        AND_QUARTER => (QUARTER_MINUTES, 1),
        EXCEPT
            if toks[k].trail.is_empty()
                && word(toks, k + 1).is_some_and(|w| QUARTER_FORMS.contains(&w)) =>
        {
            (-QUARTER_MINUTES, 2)
        }
        _ => match next.strip_prefix(AND_PREFIX).and_then(|w| {
            // 11..19 are the unit, then the ten ("وخمس عشرة" is 15), never the
            // unit alone (8:05).
            let teen = toks[k]
                .trail
                .is_empty()
                .then(|| teen_minutes(w, word(toks, k + 1)?))
                .flatten();
            match teen {
                Some(m) => Some((m, true)),
                None => minutes(w)
                    .filter(|m| (1..=LAST_MINUTE).contains(m))
                    .map(|m| (m, false)),
            }
        }) {
            Some((m, true)) => {
                let after = k + 2;
                let unit = toks[after - 1].trail.is_empty()
                    && word(toks, after).is_some_and(|w| MINUTE_WORDS.contains(&w));
                if count_follows(toks, after, unit) {
                    return Some(plain);
                }
                (m, if unit { 3 } else { 2 })
            }
            Some((m, false)) => {
                // 21..59 are the unit, then "و" + the tens ("وخمس وعشرون" is 25).
                let tens = (m < TEN && toks[k].trail.is_empty())
                    .then(|| {
                        word(toks, k + 1)?
                            .strip_prefix(AND_PREFIX)
                            .and_then(|t| number(LANG, &[t]))
                    })
                    .flatten()
                    .filter(|t| t % TEN == 0 && (TWENTY..=LAST_MINUTE).contains(t));
                let (m, words) = match tens {
                    Some(t) => (m + t, 2),
                    None => (m, 1),
                };
                let after = k + words;
                let unit = toks[after - 1].trail.is_empty()
                    && word(toks, after).is_some_and(|w| MINUTE_WORDS.contains(&w));
                if count_follows(toks, after, unit) {
                    return Some(plain);
                }
                (m, if unit { words + 1 } else { words })
            }
            None => return Some(plain),
        },
    };
    let (h, mm) = clock(h, add, HOURS_ON_DIAL);
    let h = if h == 0 { HOURS_ON_DIAL } else { h };
    Some(Span {
        len: 1 + n + extra,
        text: format!("{lead}{h}:{mm:02}"),
    })
}
