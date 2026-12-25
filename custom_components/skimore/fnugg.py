"""Parse the Fnugg record for Strandafjellet (a Skimore partner resort). No Home Assistant imports."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_DAY_NAMES = ("Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag")
_MONTHS = ("jan", "feb", "mar", "apr", "mai", "jun", "jul", "aug", "sep", "okt", "nov", "des")


def _https(url: Any) -> str | None:
    return url if isinstance(url, str) and url.startswith("https://") else None


def _hours(opening: dict, day: date) -> str:
    """Opening hours for one date; an exception day wins over the weekly pattern."""
    rule = next(
        (e for e in opening.get("exception_days") or [] if str(e.get("date", "")).startswith(day.isoformat())),
        opening.get(_WEEKDAYS[day.weekday()]) or {},
    )
    if rule.get("closed", True) or not rule.get("from") or not rule.get("to"):
        return "Stengt"
    return f"{rule['from']}–{rule['to']}".replace(":", ".")


def parse_season(record: dict[str, Any], today: date, days: int = 150) -> dict[str, str]:
    """{iso date: hours} for the coming months, to notice changes."""
    opening = record.get("_source", record).get("opening_hours") or {}
    if not opening:
        return {}
    return {
        (today + timedelta(days=i)).isoformat(): _hours(opening, today + timedelta(days=i)) for i in range(days)
    }


def parse_resort(record: dict[str, Any], today: date) -> dict[str, Any]:
    """Return the same shape as the Skimore parsers, plus the calendar and prices."""
    resort = record.get("_source", record)
    opening = resort.get("opening_hours") or {}

    calendar = []
    for offset in range(7):
        day = today + timedelta(days=offset)
        label = "I dag" if offset == 0 else "I morgen" if offset == 1 else _DAY_NAMES[day.weekday()]
        calendar.append(
            {"day": label, "date": f"{day.day}. {_MONTHS[day.month - 1]}", "times": [{"type": "", "time": _hours(opening, day)}]}
        )

    def items(key: str) -> list[dict]:
        return [
            {
                "name": i.get("name") or "",
                "open": str(i.get("status")) == "1",
                "level": i.get("slope_difficulty") if i.get("slope_difficulty") in ("green", "blue", "red", "black") else None,
            }
            for i in (resort.get(key) or {}).get("list", [])
        ]

    lifts, slopes = items("lifts"), items("slopes")
    top = ((resort.get("conditions") or {}).get("combined") or {}).get("top") or {}
    weather = []
    temperature = (top.get("temperature") or {}).get("value")
    if temperature is not None:
        weather.append(f"{temperature}°")
    if (depth := (top.get("snow") or {}).get("depth_slope")) is not None:
        weather.append(f"Snø {depth} cm")

    messages = []
    if note := top.get("condition_description"):
        messages.append({"time": str(top.get("last_updated", ""))[:10], "title": note, "text": ""})

    single = []
    for card in resort.get("lift_ticket_prices") or []:
        for key, who in (("price_adult", "Voksen"), ("price_youth", "Ungdom"), ("price_child", "Barn"), ("price_senior", "Senior")):
            if card.get(key):
                single.append({"name": card.get("card_name") or "", "info": who, "price": f"{card[key]},-"})

    location = resort.get("location") or {}
    slope_map = _https((resort.get("slope_map") or {}).get("image_full"))
    hours_today = calendar[0]["times"][0]["time"]
    season_open = resort.get("resort_open")
    return {
        "id": str(resort.get("id") or ""),
        "open": None if season_open is None else bool(season_open) and hours_today != "Stengt",
        "today": hours_today,
        "tomorrow": calendar[1]["times"][0]["time"],
        "now_weather": " · ".join(weather) or None,
        "lat": location.get("lat"),
        "lng": location.get("lon"),
        "lifts": lifts,
        "slopes": slopes,
        "lift_count": {"open": sum(i["open"] for i in lifts), "total": len(lifts)},
        "slope_count": {"open": sum(i["open"] for i in slopes), "total": len(slopes)},
        "messages": messages,
        "maps": [{"name": "Strandafjellet", "image": slope_map, "pdf": None}] if slope_map else [],
        "cameras": [],
        "weather": [],
        "calendar": calendar,
        "prices": {"single": single, "tables": []},
    }
