from __future__ import annotations

from datetime import datetime, time, timedelta

from .domain import AppConfig, CallingWindow, Cicada, DayPeriod


EVIDENCE_RANK = {"high": 3, "medium": 2, "low": 1, "unknown": 0}


def next_refresh_boundary(moment: datetime, interval_minutes: int) -> datetime:
    if (
        not isinstance(interval_minutes, int)
        or isinstance(interval_minutes, bool)
        or interval_minutes < 1
        or interval_minutes > 60
        or 60 % interval_minutes
    ):
        raise ValueError("自动更新分钟数必须是能整除 60 的 1–60 整数。")
    minute_of_day = moment.hour * 60 + moment.minute
    next_slot = (
        minute_of_day // interval_minutes + 1
    ) * interval_minutes
    midnight = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight + timedelta(minutes=next_slot)


def select_realtime(config: AppConfig, moment: datetime) -> tuple[Cicada, ...]:
    return _select(
        config,
        months={moment.month},
        at_time=moment.time(),
        preferred_month=moment.month,
    )


def select_season(
    config: AppConfig, season: str, moment: datetime
) -> tuple[Cicada, ...]:
    return _select(
        config,
        months=_season_months(config, season),
        at_time=moment.time(),
        preferred_month=None,
    )


def select_current_month_period(
    config: AppConfig, moment: datetime, period_id: str
) -> tuple[Cicada, ...]:
    period = _day_period(config, period_id)
    return _select(
        config,
        months={moment.month},
        period_windows=period.windows,
        preferred_month=moment.month,
    )


def select_season_period(
    config: AppConfig, season: str, period_id: str
) -> tuple[Cicada, ...]:
    period = _day_period(config, period_id)
    return _select(
        config,
        months=_season_months(config, season),
        period_windows=period.windows,
        preferred_month=None,
    )


def _select(
    config: AppConfig,
    *,
    months: set[int],
    preferred_month: int | None,
    at_time: time | None = None,
    period_windows: tuple[CallingWindow, ...] = (),
) -> tuple[Cicada, ...]:
    if (at_time is None) == (not period_windows):
        raise ValueError("必须且只能提供具体时间或每日时段窗口。")
    candidates = [
        cicada
        for cicada in config.cicadas
        if _base_candidate(cicada)
        and months.intersection(cicada.active_months)
        and (
            cicada.calls_at(at_time)
            if at_time is not None
            else _windows_overlap(cicada.calling_windows, period_windows)
        )
    ]
    return _limit(config, candidates, preferred_month=preferred_month)


def _windows_overlap(
    left: tuple[CallingWindow, ...],
    right: tuple[CallingWindow, ...],
) -> bool:
    return any(
        left_window.overlaps(right_window)
        for left_window in left
        for right_window in right
    )


def _season_months(config: AppConfig, season: str) -> set[int]:
    try:
        return set(config.seasons[season])
    except KeyError as exc:
        raise ValueError(f"未知季节：{season}") from exc


def _day_period(config: AppConfig, period_id: str) -> DayPeriod:
    try:
        return next(
            period for period in config.day_periods if period.id == period_id
        )
    except StopIteration as exc:
        raise ValueError(f"未知每日时段：{period_id}") from exc


def _base_candidate(cicada: Cicada) -> bool:
    return cicada.enabled and cicada.auto_eligible and cicada.media.is_file()


def _limit(
    config: AppConfig,
    candidates: list[Cicada],
    *,
    preferred_month: int | None,
) -> tuple[Cicada, ...]:
    ranked = sorted(
        candidates,
        key=lambda item: (
            -item.auto_priority,
            -(preferred_month in item.peak_months if preferred_month else False),
            -EVIDENCE_RANK[item.evidence_level],
            item.display_order,
            item.id,
        ),
    )
    selected_ids = {
        item.id for item in ranked[: config.max_auto_tracks]
    }
    return tuple(
        item
        for item in config.cicadas
        if item.id in selected_ids
    )
