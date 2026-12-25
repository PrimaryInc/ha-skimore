"""Sensors per destination."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BASE_URL, DESTINATIONS, DOMAIN, KINDS
from .coordinator import SkimoreConfigEntry, SkimoreCoordinator


@dataclass(frozen=True, kw_only=True)
class SkimoreSensor(SensorEntityDescription):
    value: Callable[[dict[str, Any]], Any]
    attributes: Callable[[dict[str, Any]], dict[str, Any]]


SENSORS = (
    SkimoreSensor(
        key="status",
        name="Status",
        icon="mdi:ski",
        value=lambda d: None if d["open"] is None else ("open" if d["open"] else "closed"),
        attributes=lambda d: {
            "hours_today": d["today"],
            "hours_tomorrow": d["tomorrow"],
            "weather": d["now_weather"],
            "check_hours": [n["title"] for n in d.get("notices", [])],
            "buy_url": d["buy_url"],
            "latitude": d["lat"],
            "longitude": d["lng"],
        },
    ),
    SkimoreSensor(
        key="lifts",
        name="Lifts open",
        icon="mdi:gondola",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda d: d["lift_count"]["open"],
        attributes=lambda d: {
            "total": d["lift_count"]["total"],
            "open_lifts": [i["name"] for i in d["lifts"] if i["open"]],
            "closed_lifts": [i["name"] for i in d["lifts"] if not i["open"]],
        },
    ),
    SkimoreSensor(
        key="slopes",
        name="Slopes open",
        icon="mdi:slope-downhill",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda d: d["slope_count"]["open"],
        attributes=lambda d: {
            "total": d["slope_count"]["total"],
            "open_slopes": [i["name"] for i in d["slopes"] if i["open"]],
            "closed_slopes": [i["name"] for i in d["slopes"] if not i["open"]],
        },
    ),
    SkimoreSensor(
        key="message",
        name="Latest message",
        icon="mdi:bullhorn",
        value=lambda d: d["messages"][0]["title"][:255] if d["messages"] else None,
        attributes=lambda d: d["messages"][0] if d["messages"] else {},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: SkimoreConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        SkimoreEntity(coordinator, slug, description)
        for slug in coordinator.slugs
        for description in SENSORS
        # Climbing and sled rental have no lifts or slopes.
        if slug not in KINDS or description.key not in ("lifts", "slopes")
    )


class SkimoreEntity(CoordinatorEntity[SkimoreCoordinator], SensorEntity):
    entity_description: SkimoreSensor
    _attr_has_entity_name = True
    _attr_attribution = "Data from skimore.no and fnugg.no (unofficial)"

    def __init__(self, coordinator: SkimoreCoordinator, slug: str, description: SkimoreSensor) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._slug = slug
        self._attr_unique_id = f"{DOMAIN}_{slug}_{description.key}"
        # Explicit ids, so dashboards can rely on them.
        self.entity_id = f"sensor.{DOMAIN}_{slug.replace('-', '_')}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, slug)},
            name=DESTINATIONS[slug],
            manufacturer="Skimore (unofficial)",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=(
                "https://www.strandafjellet.no" if slug == "strandafjellet" else f"{BASE_URL}/{slug}/status"
            ),
        )

    @property
    def available(self) -> bool:
        return super().available and self._slug in self.coordinator.data

    @property
    def native_value(self):
        return self.entity_description.value(self.coordinator.data[self._slug])

    @property
    def extra_state_attributes(self):
        return self.entity_description.attributes(self.coordinator.data[self._slug])
