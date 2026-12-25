"""Find notices whose opening hours may differ from the calendar, and calendar changes.

No Home Assistant imports, so it can be tested alone.
"""

from __future__ import annotations

from datetime import date, timedelta
import re
from typing import Any

MONTHS = ("januar", "februar", "mars", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "desember")
_MONTH = "|".join(MONTHS)

_ABOUT_HOURS = re.compile(r"åpningstid|\båpent\b|stenger|stengt|kveldsåpent|ekstraåpent|utsatt|avlys", re.I)
_CLOSURE = re.compile(r"\bstenger\b|\bholder stengt\b|\ber stengt\b|\bavlys|\butsatt\b", re.I)
_LIFTS = re.compile(r"heis|bakke|anlegg|løype|snøsone|klatre|hallen|parken|kjelke|destinasjon|\bvi\b[^.!?]{0,20}\båpent\b|\båpent\b[^.!?]{0,20}\bvi\b", re.I)
_OTHER = re.compile(r"lavvo|kjøkken|varmestue|julebord|butikk|utleie|kafe|kafé|restaurant", re.I)
_RANGE = re.compile(r"(?<![\d.])([01]?\d|2[0-4])(?:[.:]([0-5]\d))?\s*(?:[–-]|til)\s*([01]?\d|2[0-4])(?:[.:]([0-5]\d))?(?![\d.]*\d|\.\s*(?:" + _MONTH + r"))")
_AT = re.compile(r"\b(?:stenger|åpner)\b[^.!?]{0,60}?\bkl\.?\s*([01]?\d|2[0-3])(?:[.:]([0-5]\d))?", re.I)
_DATE_NAMED = re.compile(r"(?<!\d)([0-3]?\d)\.\s*(" + _MONTH + r")(?:\s+(20\d\d))?", re.I)
_KIND_WORDS = {"climbing": re.compile(r"klatre|\bHUT\b|Høyt (?:&|og) Lavt|Høyt Under Taket", re.I), "sled": re.compile(r"kjelke|akebakke|akebrett", re.I)}
_SIDE_EVENT = re.compile(r"lavvo|afterski|konsert|servering|restaurant|julebord", re.I)
_WEEKDAYS = ("mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag")
_WEEKDAY_DATE = re.compile(r"\b(" + "|".join(_WEEKDAYS) + r")\s+([0-3]?\d)\.\s*(" + _MONTH + r")", re.I)
_WEEK = re.compile(r"\buk[ea]\s+([1-9]|[1-4]\d|5[0-2])\b", re.I)
_DATE_NUMERIC = re.compile(r"(?<![\d.])([0-3]?\d)[./]([01]?\d)[./](?:20)?(\d\d)(?!\d)")


def about_kind(text: str, kind: str) -> bool:
    """Whether a notice is about this kind of place (climbing or sledding)."""
    return bool(_KIND_WORDS[kind].search(text))


def published_date(text: str, today: date) -> date | None:
    """Date from "23. desember 2026" or a message stamp like "19. desember kl. 10.53"."""
    match = re.search(r"(\d{1,2})\.\s*(" + _MONTH + r")\s*(20\d\d)?", text or "", re.I)
    if not match:
        return None
    day, month = int(match[1]), MONTHS.index(match[2].lower()) + 1
    try:
        if match[3]:
            return date(int(match[3]), month, day)
        found = date(today.year, month, day)
        return found if found <= today else date(today.year - 1, month, day)
    except ValueError:
        return None


def _named_dates(text: str, published: date) -> set[date]:
    found = set()
    for day, month, year in _DATE_NAMED.findall(text):
        number = MONTHS.index(month.lower()) + 1
        try:
            found.add(date(int(year or published.year + (number < published.month)), number, int(day)))
        except ValueError:
            pass
    for day, month, year in _DATE_NUMERIC.findall(text):
        try:
            found.add(date(2000 + int(year), int(month), int(day)))
        except ValueError:
            pass
    for week in _WEEK.findall(text):
        year = published.year + (int(week) < published.isocalendar().week - 4)
        found.update(date.fromisocalendar(year, int(week), i) for i in range(1, 8))
    return found


def _other_season(text: str, published: date) -> bool:
    """True when every "lørdag 28. mars" falls on another weekday: it is about another year."""
    matches = []
    for weekday, day, month in _WEEKDAY_DATE.findall(text):
        number = MONTHS.index(month.lower()) + 1
        try:
            when = date(published.year + (number < published.month), number, int(day))
        except ValueError:
            continue
        matches.append(when.weekday() == _WEEKDAYS.index(weekday.lower()))
    return bool(matches) and not any(matches)


def _ranges(text: str) -> set[tuple[str, str]]:
    return {
        (f"{int(h1):02}.{m1 or '00'}", f"{int(h2):02}.{m2 or '00'}")
        for h1, m1, h2, m2 in _RANGE.findall(text)
        # "kl. 10-16" or "09.00-17.00", not "7-15 år" or "2-3 dager"
        if 6 <= int(h1) < int(h2)
    }


def may_differ(title: str, text: str, published: date, season: dict[str, str], today: date) -> bool:
    """True when a notice talks about hours that the calendar does not show."""
    body = f"{title}. {text}"
    if _SIDE_EVENT.search(title) and not re.search(r"heis|bakke|åpningstid", title, re.I):
        return False
    # Only for older notices: in a fresh one a wrong weekday is a typo, not another year.
    if (today - published).days > 30 and _other_season(body, published):
        return False
    if not _ABOUT_HOURS.search(body) or (_OTHER.search(body) and not re.search(r"heis|bakke|skianlegg|løype|klatre|kjelke", body, re.I)):
        return False
    named = _named_dates(body, published)
    upcoming = {d for d in named if d >= today}
    # An older notice only matters when something it names is close.
    if (today - published).days > 30 and not any(d <= today + timedelta(days=14) for d in upcoming):
        return False
    if named and not upcoming:
        return False  # everything it mentions is over
    dates = upcoming or {today + timedelta(days=i) for i in range(14)}
    calendar = {r for d in dates for r in _ranges(season.get(d.isoformat(), ""))}
    stated = _ranges(body)
    if stated and _LIFTS.search(body) and not stated <= calendar:
        return True
    for hour, minute in _AT.findall(body):
        clock = f"{int(hour):02}.{minute or '00'}"
        if not any(clock in pair for pair in calendar):
            return True
    return bool(upcoming and _CLOSURE.search(body))


def select(candidates: list[dict[str, Any]], season: dict[str, str], today: date) -> list[dict[str, str]]:
    """The candidates to warn about. Each needs title, text, published (date) and max_age (days)."""
    found, seen = [], set()
    for item in candidates:
        published = item.get("published")
        if not published or (today - published).days > item["max_age"] or item["title"] in seen:
            continue
        if may_differ(item["title"], item["text"], published, season, today):
            seen.add(item["title"])
            found.append({"title": item["title"], "text": item["text"][:1500], "published": published.isoformat()})
    return found[:5]


def calendar_changes(old: dict[str, str], new: dict[str, str], today: date) -> list[tuple[str, str, str]]:
    """(date, before, after) for upcoming dates whose published hours changed."""
    return [
        (day, old[day], new[day])
        for day in sorted(new)
        if day >= today.isoformat() and day in old and old[day] != new[day]
    ]
