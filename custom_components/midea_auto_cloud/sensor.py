from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import Platform, UnitOfFrequency, UnitOfTemperature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .midea_entity import MideaEntity
from .platform_setup import async_setup_platform_entities


# Values decoded from the 0x30 frame in core/extra_fields.py (plus the official
# ``energy_need`` values where the vendor codec provides them).  They are added
# on top of the mapping's own sensors; existing mapping entries win.
EXTRA_SENSORS: dict[str, dict] = {
    "comp_target_freq": {
        "translation_key": "comp_target_freq",
        "device_class": SensorDeviceClass.FREQUENCY,
        "unit_of_measurement": UnitOfFrequency.HERTZ,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
    },
    "comp_actual_freq": {
        "translation_key": "comp_actual_freq",
        "device_class": SensorDeviceClass.FREQUENCY,
        "unit_of_measurement": UnitOfFrequency.HERTZ,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
    },
    "outdoor_fan_speed": {
        "translation_key": "outdoor_fan_speed",
        "unit_of_measurement": "rpm",
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
        "icon": "mdi:fan",
    },
    "outdoor_fan_speed_set": {
        "translation_key": "outdoor_fan_speed_set",
        "unit_of_measurement": "rpm",
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
        "icon": "mdi:fan",
    },
    "eev_opening": {
        "translation_key": "eev_opening",
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
        "icon": "mdi:valve",
    },
    "energy_need": {
        "translation_key": "energy_need",
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
        "icon": "mdi:gauge",
    },
    "indoor_energy_need": {
        "translation_key": "indoor_energy_need",
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 0,
        "icon": "mdi:gauge",
    },
}
EXTRA_SENSOR_DEVICE_TYPES = (0xAC, 0x44)


def _per_device_hook(
    devs: list, coordinator, device, manufacturer, rationale, config
) -> None:
    """Add compressor/outdoor sensors missing from the device mapping."""
    if device is None or device.device_type not in EXTRA_SENSOR_DEVICE_TYPES:
        return
    existing = set(
        ((config.get("entities") or {}).get(Platform.SENSOR) or {}).keys()
    )
    for key, ecfg in EXTRA_SENSORS.items():
        if key in existing:
            continue
        # energy_need lives in the AC 0x10/0x12 status; the water module does
        # not expose it, so do not create permanently unknown entities there.
        if key in ("energy_need", "indoor_energy_need"):
            if getattr(device, "category", None) != "central-air-conditioner":
                continue
        devs.append(
            MideaSensorEntity(coordinator, device, manufacturer, rationale, key, ecfg)
        )


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities for Midea devices."""
    await async_setup_platform_entities(
        hass,
        config_entry,
        async_add_entities,
        Platform.SENSOR,
        lambda coordinator, device, manufacturer, rationale, entity_key, ecfg: MideaSensorEntity(
            coordinator, device, manufacturer, rationale, entity_key, ecfg
        ),
        per_device_hook=_per_device_hook,
    )


class MideaSensorEntity(MideaEntity, SensorEntity):
    """Midea sensor entity."""

    def __init__(self, coordinator, device, manufacturer, rationale, entity_key, config):
        super().__init__(
            coordinator,
            device.device_id,
            device.device_name,
            f"T0x{device.device_type:02X}",
            device.sn,
            device.sn8,
            device.model,
            entity_key,
            device=device,
            manufacturer=manufacturer,
            rationale=rationale,
            config=config,
        )
        self._key_dynamic_unit = self._config.get("dynamic_unit")
        if "suggested_display_precision" in self._config:
            self._attr_suggested_display_precision = self._config["suggested_display_precision"]
        if "options" in self._config:
            self._attr_options = self._config["options"]

    @property
    def native_unit_of_measurement(self):
        """Return the native unit (static or device attribute driven).

        If mapping provides dynamic_unit key (e.g. "temperature_unit"), it is read from device attributes:
        - 1 => Fahrenheit
        - 0/others => Celsius
        """
        if isinstance(self._key_dynamic_unit, str):
            raw = self._get_nested_value(self._key_dynamic_unit)
            try:
                value = int(raw)
            except (TypeError, ValueError):
                value = 0
            return UnitOfTemperature.FAHRENHEIT if value == 1 else UnitOfTemperature.CELSIUS
        return super().native_unit_of_measurement

    @property
    def native_value(self):
        """Return the native value of the sensor."""
        # Use attribute from config if available, otherwise fall back to entity_key
        attribute = self._config.get("attribute", self._entity_key)
        value = self._get_nested_value(attribute)
        
        # Handle invalid string values
        if isinstance(value, str) and value.lower() in ['invalid', 'none', 'null', '']:
            return None
            
        # Try to convert to number if it's a string that looks like a number
        if isinstance(value, str):
            try:
                # Try integer first
                if '.' not in value:
                    return int(value)
                # Then float
                return float(value)
            except (ValueError, TypeError):
                # If conversion fails, return None for numeric sensors
                # or return the original string for enum sensors
                device_class = self._config.get("device_class")
                if device_class and "enum" not in device_class.lower():
                    return None
                return value
                
        return value
