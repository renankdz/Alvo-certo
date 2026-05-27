"""Value objects used by the prospecting domain."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Cnpj:
    """Normalized Brazilian CNPJ."""

    value: str

    def __post_init__(self) -> None:
        cleaned = re.sub(r"\D", "", self.value)
        if cleaned and len(cleaned) != 14:
            raise ValueError("CNPJ must have 14 digits")
        object.__setattr__(self, "value", cleaned)

    @property
    def is_empty(self) -> bool:
        return not self.value


@dataclass(frozen=True)
class Address:
    """Company address as reported by public sources."""

    street: str = ""
    number: str = ""
    district: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""

    @property
    def display(self) -> str:
        parts = [self.street, self.number, self.district, self.city, self.state]
        return ", ".join(part for part in parts if part)

    @property
    def is_consistent(self) -> bool:
        return bool(self.city and self.state)


@dataclass(frozen=True)
class GeoPoint:
    """Latitude and longitude pair."""

    latitude: float = 0.0
    longitude: float = 0.0

    @property
    def is_known(self) -> bool:
        return self.latitude != 0.0 and self.longitude != 0.0
