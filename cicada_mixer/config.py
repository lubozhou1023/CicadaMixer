from __future__ import annotations

import re
import tomllib
from datetime import time
from pathlib import Path
from typing import Any

from .domain import (
    AppConfig,
    CallingWindow,
    Cicada,
    ConfigLoadResult,
    DayPeriod,
    Source,
)


class ConfigError(ValueError):
    """A fatal configuration error."""


ROOT_FIELDS = {
    "schema_version",
    "max_auto_tracks",
    "auto_refresh_minutes",
    "seasons",
    "day_periods",
    "sources",
    "cicadas",
}
SEASON_NAMES = {"spring", "summer", "autumn", "winter"}
SOURCE_FIELDS = {"title", "url", "accessed"}
DAY_PERIOD_FIELDS = {"id", "label_zh", "windows"}
CICADA_FIELDS = {
    "id",
    "display_order",
    "enabled",
    "auto_eligible",
    "auto_priority",
    "common_name_zh",
    "scientific_name",
    "media",
    "volume",
    "active_months",
    "peak_months",
    "calling_windows",
    "evidence_level",
    "evidence_note",
    "source_ids",
}
EVIDENCE_LEVELS = {"high", "medium", "low", "unknown"}
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
WINDOW_PATTERN = re.compile(
    r"^(?P<sh>[01]\d|2[0-3]):(?P<sm>[0-5]\d)-"
    r"(?P<eh>[01]\d|2[0-3]):(?P<em>[0-5]\d)$"
)


def load_config(path: Path) -> ConfigLoadResult:
    path = path.resolve()
    try:
        with path.open("rb") as handle:
            raw = tomllib.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"找不到配置文件：{path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"配置文件 TOML 语法错误：{exc}") from exc
    except OSError as exc:
        raise ConfigError(f"无法读取配置文件 {path}：{exc}") from exc

    _reject_unknown(raw, ROOT_FIELDS, "根节点")
    schema_version = _integer(raw, "schema_version", minimum=2, maximum=2)
    max_auto_tracks = _integer(
        raw, "max_auto_tracks", minimum=1, maximum=17
    )
    auto_refresh_minutes = _parse_auto_refresh_minutes(
        raw.get("auto_refresh_minutes", 30)
    )
    seasons = _parse_seasons(raw.get("seasons"))
    day_periods = _parse_day_periods(raw.get("day_periods"))
    sources = _parse_sources(raw.get("sources"))

    cicada_items = raw.get("cicadas")
    if not isinstance(cicada_items, list):
        raise ConfigError("根节点字段 cicadas 必须是 [[cicadas]] 数组。")

    warnings: list[str] = []
    cicadas: list[Cicada] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(cicada_items, start=1):
        label = f"cicadas 第 {index} 项"
        try:
            cicada = _parse_cicada(
                item,
                label=label,
                config_dir=path.parent,
                source_ids=set(sources),
            )
            if cicada.id in seen_ids:
                raise ConfigError(f"重复 id：{cicada.id}")
            seen_ids.add(cicada.id)
            if not cicada.media.is_file():
                warnings.append(
                    f"{cicada.display_name}：媒体不存在，已跳过（{cicada.media}）"
                )
                continue
            cicadas.append(cicada)
        except ConfigError as exc:
            warnings.append(f"{label}已跳过：{exc}")

    if not cicadas:
        raise ConfigError("配置中没有可用物种。")
    cicadas.sort(key=lambda item: (item.display_order, item.id))
    config = AppConfig.create(
        schema_version=schema_version,
        max_auto_tracks=max_auto_tracks,
        auto_refresh_minutes=auto_refresh_minutes,
        seasons=seasons,
        day_periods=day_periods,
        cicadas=cicadas,
        sources=sources,
    )
    return ConfigLoadResult(config=config, warnings=tuple(warnings))


def _parse_seasons(value: Any) -> dict[str, tuple[int, ...]]:
    if not isinstance(value, dict):
        raise ConfigError("字段 seasons 必须是表。")
    _reject_unknown(value, SEASON_NAMES, "seasons")
    missing = SEASON_NAMES - value.keys()
    if missing:
        raise ConfigError(f"seasons 缺少字段：{', '.join(sorted(missing))}")
    result = {
        name: _month_tuple(value[name], f"seasons.{name}", allow_empty=False)
        for name in sorted(SEASON_NAMES)
    }
    flattened = [month for months in result.values() for month in months]
    if sorted(flattened) != list(range(1, 13)):
        raise ConfigError("四季月份必须恰好覆盖 1–12 月，且不能重复。")
    return result


def _parse_auto_refresh_minutes(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError("根节点.auto_refresh_minutes 必须是整数。")
    if value < 1 or value > 60 or 60 % value:
        raise ConfigError(
            "根节点.auto_refresh_minutes 必须是能整除 60 的 1–60 整数。"
        )
    return value


def _parse_sources(value: Any) -> dict[str, Source]:
    if not isinstance(value, dict):
        raise ConfigError("字段 sources 必须是表。")
    sources: dict[str, Source] = {}
    for source_id, item in value.items():
        if not ID_PATTERN.fullmatch(source_id) or not isinstance(item, dict):
            raise ConfigError(f"无效来源：{source_id}")
        _reject_unknown(item, SOURCE_FIELDS, f"sources.{source_id}")
        sources[source_id] = Source(
            id=source_id,
            title=_text(item, "title", f"sources.{source_id}"),
            url=_text(item, "url", f"sources.{source_id}"),
            accessed=_text(item, "accessed", f"sources.{source_id}"),
        )
    return sources


def _parse_day_periods(value: Any) -> list[DayPeriod]:
    if not isinstance(value, list) or not value:
        raise ConfigError(
            "字段 day_periods 必须是一个或多个 [[day_periods]]。"
        )
    result: list[DayPeriod] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(value, start=1):
        label = f"day_periods 第 {index} 项"
        if not isinstance(item, dict):
            raise ConfigError(f"{label}必须是 TOML 表。")
        _reject_unknown(item, DAY_PERIOD_FIELDS, label)
        missing = DAY_PERIOD_FIELDS - item.keys()
        if missing:
            raise ConfigError(f"{label}缺少字段：{', '.join(sorted(missing))}")
        item_id = _text(item, "id", label)
        if (
            not ID_PATTERN.fullmatch(item_id)
            or item_id in {"realtime", "custom"}
        ):
            raise ConfigError(
                f"{label}.id 必须是非保留的 snake_case。"
            )
        if item_id in seen_ids:
            raise ConfigError(f"重复每日时段 id：{item_id}")
        seen_ids.add(item_id)
        windows_raw = item["windows"]
        if not isinstance(windows_raw, list) or not windows_raw or not all(
            isinstance(window, str) for window in windows_raw
        ):
            raise ConfigError(f"{label}.windows 必须是非空字符串数组。")
        result.append(
            DayPeriod(
                id=item_id,
                label_zh=_text(item, "label_zh", label),
                windows=tuple(
                    _parse_window(window, label) for window in windows_raw
                ),
            )
        )
    return result


def _parse_cicada(
    value: Any,
    *,
    label: str,
    config_dir: Path,
    source_ids: set[str],
) -> Cicada:
    if not isinstance(value, dict):
        raise ConfigError("必须是 TOML 表。")
    _reject_unknown(value, CICADA_FIELDS, label)
    missing = CICADA_FIELDS - value.keys()
    if missing:
        raise ConfigError(f"缺少字段：{', '.join(sorted(missing))}")

    item_id = _text(value, "id", label)
    if not ID_PATTERN.fullmatch(item_id):
        raise ConfigError("id 必须是以小写字母开头的 snake_case。")

    active_months = _month_tuple(
        value["active_months"], f"{label}.active_months", allow_empty=True
    )
    peak_months = _month_tuple(
        value["peak_months"], f"{label}.peak_months", allow_empty=True
    )
    if not set(peak_months).issubset(active_months):
        raise ConfigError("peak_months 必须是 active_months 的子集。")

    windows_raw = value["calling_windows"]
    if not isinstance(windows_raw, list) or not all(
        isinstance(item, str) for item in windows_raw
    ):
        raise ConfigError("calling_windows 必须是字符串数组。")
    windows = tuple(_parse_window(item, label) for item in windows_raw)

    evidence = _text(value, "evidence_level", label)
    if evidence not in EVIDENCE_LEVELS:
        raise ConfigError(
            f"evidence_level 必须是 {', '.join(sorted(EVIDENCE_LEVELS))}。"
        )

    referenced_sources = _string_tuple(value["source_ids"], "source_ids")
    missing_sources = set(referenced_sources) - source_ids
    if missing_sources:
        raise ConfigError(
            f"source_ids 引用了未定义来源：{', '.join(sorted(missing_sources))}"
        )

    enabled = _boolean(value, "enabled", label)
    auto_eligible = _boolean(value, "auto_eligible", label)
    if auto_eligible and (
        not enabled or not active_months or not windows or evidence == "unknown"
    ):
        raise ConfigError(
            "auto_eligible=true 要求 enabled、月份、时段和非 unknown 证据。"
        )

    media_text = _text(value, "media", label)
    if "://" in media_text:
        raise ConfigError("media 只能是本地路径，不能是 URL。")
    media = Path(media_text)
    if not media.is_absolute():
        media = config_dir / media
    media = media.resolve()

    return Cicada(
        id=item_id,
        display_order=_integer(
            value, "display_order", minimum=0, maximum=1_000_000, label=label
        ),
        enabled=enabled,
        auto_eligible=auto_eligible,
        auto_priority=_integer(
            value, "auto_priority", minimum=0, maximum=100, label=label
        ),
        common_name_zh=_text(value, "common_name_zh", label),
        scientific_name=_text(value, "scientific_name", label),
        media=media,
        volume=_integer(value, "volume", minimum=0, maximum=100, label=label),
        active_months=active_months,
        peak_months=peak_months,
        calling_windows=windows,
        evidence_level=evidence,
        evidence_note=_text(value, "evidence_note", label),
        source_ids=referenced_sources,
    )


def _parse_window(value: str, label: str) -> CallingWindow:
    match = WINDOW_PATTERN.fullmatch(value)
    if not match:
        raise ConfigError(
            f"{label}.calling_windows 的 {value!r} 必须使用 HH:MM-HH:MM。"
        )
    start = time(int(match["sh"]), int(match["sm"]))
    end = time(int(match["eh"]), int(match["em"]))
    if start == end:
        raise ConfigError("calling_windows 的开始和结束不能相同。")
    return CallingWindow(start=start, end=end)


def _month_tuple(value: Any, label: str, *, allow_empty: bool) -> tuple[int, ...]:
    if not isinstance(value, list) or not all(
        isinstance(item, int) and not isinstance(item, bool) for item in value
    ):
        raise ConfigError(f"{label} 必须是月份整数数组。")
    if not allow_empty and not value:
        raise ConfigError(f"{label} 不能为空。")
    if any(item < 1 or item > 12 for item in value):
        raise ConfigError(f"{label} 只能包含 1–12。")
    if len(set(value)) != len(value):
        raise ConfigError(f"{label} 不能包含重复月份。")
    return tuple(value)


def _string_tuple(value: Any, field: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise ConfigError(f"{field} 必须是非空字符串数组。")
    if len(set(value)) != len(value):
        raise ConfigError(f"{field} 不能重复。")
    return tuple(value)


def _integer(
    value: dict[str, Any],
    field: str,
    *,
    minimum: int,
    maximum: int,
    label: str = "根节点",
) -> int:
    result = value.get(field)
    if not isinstance(result, int) or isinstance(result, bool):
        raise ConfigError(f"{label}.{field} 必须是整数。")
    if not minimum <= result <= maximum:
        raise ConfigError(f"{label}.{field} 必须在 {minimum}–{maximum} 之间。")
    return result


def _boolean(value: dict[str, Any], field: str, label: str) -> bool:
    result = value.get(field)
    if not isinstance(result, bool):
        raise ConfigError(f"{label}.{field} 必须是布尔值。")
    return result


def _text(value: dict[str, Any], field: str, label: str) -> str:
    result = value.get(field)
    if not isinstance(result, str) or not result.strip():
        raise ConfigError(f"{label}.{field} 必须是非空字符串。")
    return result.strip()


def _reject_unknown(
    value: dict[str, Any], allowed: set[str], label: str
) -> None:
    unknown = value.keys() - allowed
    if unknown:
        raise ConfigError(f"{label}包含未知字段：{', '.join(sorted(unknown))}")
