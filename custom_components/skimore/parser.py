"""Parse Skimore's public pages. No Home Assistant imports, so it can be tested alone."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from typing import Any

from bs4 import BeautifulSoup

# Slope difficulty markers on the status page.
_LEVELS = {"g": "green", "b": "blue", "r": "red", "s": "black"}


def _soup(page: str) -> BeautifulSoup:
    return BeautifulSoup(page, "html.parser")


def _text(node) -> str:
    return node.get_text(" ", strip=True) if node else ""


def _https(url: Any) -> str | None:
    """Only pass https links on to the dashboard."""
    return url if isinstance(url, str) and url.startswith("https://") else None


def _json_scripts(soup: BeautifulSoup) -> list[Any]:
    found = []
    for script in soup.find_all("script", type="application/json"):
        try:
            found.append(json.loads(script.string or ""))
        except ValueError:
            continue
    return found


def parse_status(page: str, slug: str) -> dict[str, Any]:
    """Parse /<slug>/status into one destination's live data."""
    soup = _soup(page)
    header = {}
    node = soup.find("script", id="headerAnleggData")
    if node:
        header = next((d for d in json.loads(node.string) if d.get("url") == f"/{slug}"), {})

    lifts: list[dict] = []
    slopes: list[dict] = []
    for card in soup.select(".af-sp__kort[data-sp-gruppe]"):
        title = _text(card.select_one(".af-sp__kort-head b")).lower()
        target = lifts if title.startswith("heis") else slopes
        for row in card.select("li.af-sp__rad"):
            marker = row.select_one(".af-sp__niv")
            level = next(
                (_LEVELS.get(c.rsplit("--", 1)[1]) for c in (marker.get("class", []) if marker else []) if "--" in c),
                None,
            )
            target.append(
                {
                    "name": _text(row.select_one(".af-sp__navn > span")),
                    "open": "is-closed" not in row.get("class", []),
                    "level": level,
                }
            )
    # SNØ (indoor) uses zones (alpine, park, cross-country, ice wall) instead.
    for zone in soup.select(".af-sn__sone"):
        zone_name = _text(zone.select_one(".af-sn__sone-head b"))
        for row in zone.select("li.af-sn__rad"):
            slopes.append(
                {
                    "name": _text(row.select_one(".af-sn__navn b")),
                    "open": "is-closed" not in row.get("class", []),
                    "level": None,
                    "zone": zone_name,
                    "note": " · ".join(
                        t for t in (_text(row.select_one(".af-sn__navn small")), _text(row.select_one(".af-sn__kom"))) if t
                    ),
                }
            )

    messages = []
    for item in soup.select("ul.af-sp__meld > li"):
        message = {
            "time": _text(item.select_one(".af-sp__meld-tid")),
            "title": _text(item.select_one("div b")),
            "text": _text(item.select_one("div p")),
        }
        if message not in messages:  # the site sometimes lists a notice twice
            messages.append(message)

    maps: list[dict] = []
    cameras: list[dict] = []
    for data in _json_scripts(soup):
        if not isinstance(data, dict):
            continue
        for item in data.get("kart", []):
            if url := _https(item.get("bilde")):
                maps.append({"name": item.get("navn") or "", "image": url, "pdf": _https(item.get("pdf"))})
        for item in data.get("snap", []):
            if url := _https(item.get("bildeUrl")):
                cameras.append({"name": item.get("navn") or "", "image": url})

    weather = []
    for day in soup.select(".af-wx__day"):
        label = next((s.strip() for s in day.find_all(string=True, recursive=False) if s.strip()), "")
        icon = day.find("img")
        weather.append({"day": label, "temp": _text(day.find("b")), "icon": _https(icon.get("src")) if icon else None})

    live = soup.select_one(".af-cam[data-video]")

    def counts(key: str, items: list[dict]) -> dict[str, int]:
        # The lists are what the page shows; the header totals can include hidden items.
        if items:
            return {"open": sum(i["open"] for i in items), "total": len(items)}
        data = header.get(key) or {}
        return {"open": data.get("apne") or 0, "total": data.get("totalt") or 0}

    status = header.get("status")
    hours = header.get("tider") or {}
    conditions = header.get("stripe") or []
    return {
        "slug": slug,
        "id": header.get("id"),
        "open": None if status is None else status == "apent",
        "today": hours.get("idag"),
        "tomorrow": hours.get("imorgen"),
        "now_weather": conditions[1].get("tekst") if len(conditions) > 1 else None,
        "lat": header.get("lat"),
        "lng": header.get("lng"),
        "buy_url": _https(header.get("kjop")),
        "live_url": _https(live.get("data-video")) if live else None,
        "lifts": lifts,
        "slopes": slopes,
        "lift_count": counts("heiser", lifts),
        "slope_count": counts("loyper", slopes),
        "messages": messages,
        "maps": maps,
        "cameras": cameras,
        "weather": weather,
    }


def parse_hours(page: str) -> list[dict[str, Any]]:
    """Today and the next six days from /<slug>/apningstider."""
    days = []
    for card in _soup(page).select("ul.af-at__kort > li.af-at__k"):
        label = card.select_one(".af-at__k-dag")
        rows = card.select(".af-at__k-rad")
        if rows:
            times = [{"type": r.get("title") or "", "time": _text(r.select_one(".af-at__k-tid"))} for r in rows]
        else:
            times = [{"type": "", "time": _text(card.select_one(".af-at__k-tid"))}]
        days.append(
            {
                "day": _text(label.find("b")) if label else "",
                "date": _text(label.find("small")) if label else "",
                "times": times,
            }
        )
    return days


def parse_prices(page: str) -> dict[str, Any]:
    """Guest pass prices from /<slug>/priser."""
    soup = _soup(page)
    single = []
    for row in soup.select("ul.af-pr__gk > li"):
        single.append(
            {
                "name": _text(row.select_one(".af-pr__navn b")),
                "info": _text(row.select_one(".af-pr__navn small")),
                "price": _text(row.select_one(".af-pr__gk-pris")),
            }
        )
    tables = []
    for table in soup.select(".af-pr__tab[role=table]"):
        head = [_text(c) for c in table.select(".af-pr__rad--head > span")]
        rows = []
        for row in table.select(".af-pr__rad:not(.af-pr__rad--head)"):
            rows.append(
                {
                    "name": _text(row.select_one(".af-pr__navn b")),
                    "info": _text(row.select_one(".af-pr__navn small")),
                    "prices": [_text(c) for c in row.select(".af-pr__c")],
                }
            )
        if rows:
            tables.append({"name": table.get("aria-label") or "", "columns": head[1:], "rows": rows})
    # Rental lists (climbing gear, sleds) have their own markup.
    for table in soup.select(".af-pr__et"):
        head = [_text(c) for c in table.select(".af-pr__et-rad--head > span")]
        rows = [
            {
                "name": _text(row.select_one(".af-pr__navn b")),
                "info": _text(row.select_one(".af-pr__navn small")),
                "prices": [_text(c) for c in row.select("[data-label]")],
            }
            for row in table.select(".af-pr__et-rad:not(.af-pr__et-rad--head)")
        ]
        if rows and head:
            tables.append({"name": head[0].rstrip(":"), "columns": head[1:], "rows": rows})
    return {"single": single, "tables": tables}


# Holiday notices: the calendar can disagree with a destination's own dated list
# of holiday hours (Uvdal, Christmas 2026). The dated list wins.
_HOLIDAY_MONTHS = {name: number for number, name in enumerate(
    ("januar", "februar", "mars", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "desember"), 1)}
_HOLIDAY_LINE = re.compile(
    r"(\d{1,2})\.(?:\s*[–-]\s*(\d{1,2})\.)?\s*(januar|februar|mars|april|mai|juni|juli|august|september|oktober|november|desember)(?:\s*\([^)]*\))?\s*:?\s*(?:kl\.?\s*)?"
    r"(\d{1,2})[.:](\d{2})\s*[–-]\s*(\d{1,2})[.:](\d{2})"
)
_MONTH_SHORT = ("jan", "feb", "mar", "apr", "mai", "jun", "jul", "aug", "sep", "okt", "nov", "des")


def article_links(page: str, slug: str) -> list[str]:
    """The newest articles on /<slug>/nyheter, plus any whose name suggests a holiday."""
    found = []
    for link in _soup(page).find_all("a", href=True):
        href = link["href"].split("#")[0].split("?")[0]
        if href.startswith(f"/{slug}/nyheter/") and href not in found:
            found.append(href)
    holiday = re.compile(r"jul(?!ebord)|vinterferie|paske|apningstid|ferie")
    return found[:10] + [h for h in found[10:] if holiday.search(h.rsplit("/", 1)[-1])][:4]


def parse_article(page: str) -> dict[str, str]:
    """Title, publication line and body text of a news article."""
    soup = _soup(page)
    title = _text(soup.find("h1")) or _text(soup.find("title")).split(" – ")[0]
    for node in soup(["script", "style", "nav", "header", "footer", "h1"]):
        node.decompose()
    text = " ".join(_text(soup.find("article") or soup.find("main") or soup.body or soup).split())
    # The publication line normally follows the body.
    published = re.search(r"Publisert\s+(\d{1,2}\.\s*\w+\s+20\d\d)(?:\s+kl\.\s*[\d.:]+)?", text)
    if published:
        text = text[: published.start()].strip() or text[published.end() :]
    return {"title": title, "published": published[1] if published else "", "text": text.split("Flere nyheter")[0].strip()}


def parse_season(page: str) -> dict[str, str]:
    """{iso date: hours} for every date in the calendar on /<slug>/apningstider."""
    for data in _json_scripts(_soup(page)):
        if isinstance(data, dict) and isinstance(data.get("dager"), dict):
            season = {}
            for day, info in data["dager"].items():
                if info.get("none") or not info.get("tid"):
                    continue
                parts = [p.get("tid") for p in info.get("sett") or [] if p.get("tid")]
                season[day] = " / ".join(parts) or info["tid"]
            return season
    return {}


def parse_holiday(page: str) -> dict[str, str]:
    """{iso date: "HH.MM–HH.MM"} for the ski lifts, from a holiday article."""
    soup = _soup(page)
    for node in soup(["script", "style", "nav", "header", "footer"]):
        node.decompose()
    text = " ".join(soup.get_text(" ").split())
    published = re.search(r"Publisert\s+(\d{1,2})\.\s*(\w+)\s+(20\d\d)", text)
    # Only a lift list or an opening-hours table; restaurant hours follow their own dates.
    start = text.find("Skiheis")
    if start < 0:
        start = text.find("Dato Åpningstid")
    if not published or published[2].lower() not in _HOLIDAY_MONTHS or start < 0:
        return {}
    year, published_month = int(published[3]), _HOLIDAY_MONTHS[published[2].lower()]
    posted = date(year, published_month, int(published[1]))
    hours: dict[str, str] = {}
    for first, last, month, h1, m1, h2, m2 in _HOLIDAY_LINE.findall(text[start:]):
        for day in range(int(first), int(last or first) + 1):
            try:
                number = _HOLIDAY_MONTHS[month]
                when = date(year + (number < published_month), number, day)
            except ValueError:
                continue
            # A list for something months away is probably last season's, posted again.
            if not -30 <= (when - posted).days <= 110:
                continue
            hours.setdefault(when.isoformat(), f"{int(h1):02}.{m1}–{int(h2):02}.{m2}")
    return hours


def close_when_closed(data: dict[str, Any]) -> dict[str, Any]:
    """A closed resort has nothing open, whatever its lift and slope lists still say."""
    if data.get("open") is not False:
        return data
    result = dict(data)
    result["listed_open"] = {k: data[f"{k[:-1]}_count"]["open"] for k in ("lifts", "slopes")}
    for kind in ("lift", "slope"):
        result[f"{kind}s"] = [{**item, "open": False} for item in data[f"{kind}s"]]
        result[f"{kind}_count"] = {**data[f"{kind}_count"], "open": 0}
    return result


def apply_holiday(data: dict[str, Any], holiday: dict[str, str], now: datetime) -> dict[str, Any]:
    """Return the destination with holiday hours in place of the calendar's."""
    if not holiday:
        return data

    def label(day: date) -> str:
        return f"{day.day}. {_MONTH_SHORT[day.month - 1]}"

    def same(a: str | None, b: str) -> bool:
        return re.sub(r"\D", "", a or "") == re.sub(r"\D", "", b)

    by_label = {label(date.fromisoformat(k)): v for k, v in holiday.items()}
    calendar = [
        {**day, "times": [{"type": "", "time": by_label[day["date"]]}]}
        if day["date"] in by_label and len(day["times"]) == 1 and not day["times"][0]["type"]
        else day
        for day in data.get("calendar", [])
    ]
    result = {**data, "calendar": calendar}
    today = holiday.get(now.date().isoformat())
    if today and not same(data.get("today"), today):
        result["hours_note"] = {"used": today, "calendar": data.get("today")}
    if today:
        result["today"] = today
        opens, closes = today.split("–")
        result["open"] = bool(data.get("open")) and opens <= now.strftime("%H.%M") < closes
    if tomorrow := holiday.get((now.date() + timedelta(days=1)).isoformat()):
        result["tomorrow"] = tomorrow
    return result
