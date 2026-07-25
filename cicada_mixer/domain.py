from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from pathlib import Path
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True, slots=True)
class CallingWindow:
    start: time
    end: time

    def contains(self, value: time) -> bool:
        if self.start < self.end:
            return self.start <= value < self.end
        return value >= self.start or value < self.end

    def overlaps(self, other: CallingWindow) -> bool:
        return any(
            max(left_start, right_start) < min(left_end, right_end)
            for left_start, left_end in self._segments()
            for right_start, right_end in other._segments()
        )

    def _segments(self) -> tuple[tuple[int, int], ...]:
        start = self.start.hour * 60 + self.start.minute
        end = self.end.hour * 60 + self.end.minute
        if start < end:
            return ((start, end),)
        return ((start, 24 * 60), (0, end))


@dataclass(frozen=True, slots=True)
class DayPeriod:
    id: str
    label_zh: str
    windows: tuple[CallingWindow, ...]


@dataclass(frozen=True, slots=True)
class Cicada:
    id: str
    display_order: int
    enabled: bool
    auto_eligible: bool
    auto_priority: int
    common_name_zh: str
    scientific_name: str
    media: Path
    volume: int
    active_months: tuple[int, ...]
    peak_months: tuple[int, ...]
    calling_windows: tuple[CallingWindow, ...]
    evidence_level: str
    evidence_note: str
    source_ids: tuple[str, ...]

    @property
    def display_name(self) -> str:
        return f"{self.common_name_zh}  ·  {self.scientific_name}"

    def calls_at(self, value: time) -> bool:
        return any(window.contains(value) for window in self.calling_windows)


@dataclass(frozen=True, slots=True)
class Source:
    id: str
    title: str
    url: str
    accessed: str


@dataclass(frozen=True, slots=True)
class AppConfig:
    schema_version: int
    max_auto_tracks: int
    auto_refresh_minutes: int
    seasons: Mapping[str, tuple[int, ...]]
    day_periods: tuple[DayPeriod, ...]
    cicadas: tuple[Cicada, ...]
    sources: Mapping[str, Source]

    @classmethod
    def create(
        cls,
        *,
        schema_version: int,
        max_auto_tracks: int,
        auto_refresh_minutes: int,
        seasons: dict[str, tuple[int, ...]],
        day_periods: list[DayPeriod],
        cicadas: list[Cicada],
        sources: dict[str, Source],
    ) -> AppConfig:
        return cls(
            schema_version=schema_version,
            max_auto_tracks=max_auto_tracks,
            auto_refresh_minutes=auto_refresh_minutes,
            seasons=MappingProxyType(dict(seasons)),
            day_periods=tuple(day_periods),
            cicadas=tuple(cicadas),
            sources=MappingProxyType(dict(sources)),
        )


@dataclass(frozen=True, slots=True)
class ConfigLoadResult:
    config: AppConfig
    warnings: tuple[str, ...]
