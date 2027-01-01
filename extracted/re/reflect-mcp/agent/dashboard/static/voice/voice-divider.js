/* @scry.entry
id: code.voice-divider-label~2783ee1c
kind: code
status: active
weight: 0.6
tags: ["topic:voice", "voice", "topic:context-window", "context-window",
       "scope:dashboard", "dashboard", "divider", "reconnect", "relative-date"]
summary: >
  The label of the /voice "Reconnected" divider (design
  voice-context-window section 7, question 5: mock 1 with a relative
  date). dividerLabel(newestRowAtMs, nowMs) names when the earlier
  conversation left off, in the device's own time zone: "today 2:10 PM",
  "yesterday 9:10 PM" (previous calendar day, under 24 hours), a weekday
  (24 hours or older, 1 to 6 calendar days back), "Dec 8" (7 or more
  days back), "Dec 8, 2025" (a previous year). A time in the future reads
  as today. Plain JS beside the engine so node tests it under any TZ.
  Also: dividerLabel, Reconnected left off, relative date label, today
  yesterday weekday date, local time zone, restored rows divider.
rationale: >
  Restored rows from an earlier call need one line that says how old
  they are; the originator chose a relative date on the divider
  (2026-12-15) and the window never expires.
applies: >
  changing the Reconnected divider text, changing how restored voice rows
  are dated
seeded_questions:
  - "What does the /voice Reconnected divider say?"
  - "dividerLabel today yesterday weekday date"
implements: ["design.voice-context-window~cd98c8af#7"]
@scry.entry.end */

const DAY_MS = 86400000;

function _calendarDays(from, to) {
  const a = Date.UTC(from.getFullYear(), from.getMonth(), from.getDate());
  const b = Date.UTC(to.getFullYear(), to.getMonth(), to.getDate());
  return Math.round((b - a) / DAY_MS);
}

/**
 * When the earlier conversation left off, for the divider: "Reconnected
 * · left off today 2:10 PM". `locale` is for tests; the page passes none
 * and gets the device's. No time zone option: the device's zone applies.
 */
export function dividerLabel(newestAtMs, nowMs, locale) {
  const now = new Date(nowMs);
  const then = new Date(Math.min(newestAtMs, nowMs));
  const days = _calendarDays(then, now);
  const fmt = (opts) => new Intl.DateTimeFormat(locale, opts).format(then);
  let when;
  if (days <= 0) {
    when = 'today ' + fmt({ hour: 'numeric', minute: '2-digit' });
  } else if (days === 1 && nowMs - then.getTime() < DAY_MS) {
    when = 'yesterday ' + fmt({ hour: 'numeric', minute: '2-digit' });
  } else if (days < 7) {
    when = fmt({ weekday: 'long' });
  } else if (then.getFullYear() === now.getFullYear()) {
    when = fmt({ month: 'short', day: 'numeric' });
  } else {
    when = fmt({ month: 'short', day: 'numeric', year: 'numeric' });
  }
  return 'Reconnected · left off ' + when;
}
