from datetime import datetime, time, timezone
from pathlib import Path
import unittest

from cicada_mixer.config import load_config
from cicada_mixer.domain import CallingWindow
from cicada_mixer.scheduler import (
    select_current_month_period,
    next_refresh_boundary,
    select_realtime,
    select_season,
    select_season_period,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class SchedulerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(PROJECT_ROOT / "config.toml").config

    def test_realtime_morning_selects_purana_in_summer(self) -> None:
        selected = select_realtime(
            self.config, datetime(2026, 7, 24, 6, 0)
        )
        self.assertIn("purana_apicalis", {item.id for item in selected})

    def test_realtime_excludes_purana_after_morning(self) -> None:
        selected = select_realtime(
            self.config, datetime(2026, 7, 24, 12, 0)
        )
        self.assertNotIn("purana_apicalis", {item.id for item in selected})

    def test_unknown_species_never_enters_auto_mode(self) -> None:
        for month in range(1, 13):
            selected = select_realtime(
                self.config, datetime(2026, month, 15, 12, 0)
            )
            self.assertNotIn(
                "platypleura_hilpa", {item.id for item in selected}
            )

    def test_season_selection_respects_track_limit(self) -> None:
        selected = select_season(
            self.config, "summer", datetime(2026, 1, 15, 14, 0)
        )
        self.assertLessEqual(len(selected), self.config.max_auto_tracks)

    def test_calling_window_is_half_open(self) -> None:
        window = CallingWindow(start=time(5, 30), end=time(8, 0))
        self.assertTrue(window.contains(time(5, 30)))
        self.assertFalse(window.contains(time(8, 0)))

    def test_calling_window_can_cross_midnight(self) -> None:
        window = CallingWindow(start=time(18, 0), end=time(1, 0))
        self.assertTrue(window.contains(time(23, 0)))
        self.assertTrue(window.contains(time(0, 30)))
        self.assertFalse(window.contains(time(12, 0)))

    def test_calling_window_overlap_excludes_touching_endpoints(self) -> None:
        dawn = CallingWindow(start=time(5, 0), end=time(7, 30))
        morning = CallingWindow(start=time(7, 30), end=time(12, 0))
        self.assertFalse(dawn.overlaps(morning))

    def test_calling_window_overlap_supports_cross_midnight(self) -> None:
        night = CallingWindow(start=time(19, 0), end=time(5, 0))
        late = CallingWindow(start=time(23, 0), end=time(1, 0))
        daytime = CallingWindow(start=time(8, 0), end=time(18, 0))
        self.assertTrue(night.overlaps(late))
        self.assertFalse(night.overlaps(daytime))

    def test_current_month_day_period_selects_by_window_overlap(self) -> None:
        selected = select_current_month_period(
            self.config, datetime(2026, 7, 24, 12, 0), "dawn"
        )
        self.assertIn("purana_apicalis", {item.id for item in selected})

    def test_night_period_has_no_current_summer_matches(self) -> None:
        selected = select_season_period(self.config, "summer", "night")
        self.assertEqual((), selected)

    def test_unknown_day_period_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "未知每日时段"):
            select_current_month_period(
                self.config, datetime(2026, 7, 24, 12, 0), "missing"
            )

    def test_next_refresh_aligns_to_half_hour(self) -> None:
        self.assertEqual(
            datetime(2026, 7, 24, 10, 30),
            next_refresh_boundary(datetime(2026, 7, 24, 10, 7), 30),
        )

    def test_refresh_at_boundary_advances_to_next_boundary(self) -> None:
        self.assertEqual(
            datetime(2026, 7, 24, 11, 0),
            next_refresh_boundary(datetime(2026, 7, 24, 10, 30), 30),
        )

    def test_refresh_boundary_rolls_to_next_day_and_keeps_timezone(self) -> None:
        moment = datetime(2026, 7, 24, 23, 45, tzinfo=timezone.utc)
        self.assertEqual(
            datetime(2026, 7, 25, 0, 0, tzinfo=timezone.utc),
            next_refresh_boundary(moment, 30),
        )

    def test_invalid_refresh_interval_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "整除 60"):
            next_refresh_boundary(datetime(2026, 7, 24, 10, 0), 17)


if __name__ == "__main__":
    unittest.main()
