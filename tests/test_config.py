from pathlib import Path
import unittest

from cicada_mixer.config import load_config


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ConfigTests(unittest.TestCase):
    def test_project_config_loads_all_media(self) -> None:
        result = load_config(PROJECT_ROOT / "config.toml")
        self.assertEqual(17, len(result.config.cicadas))
        self.assertEqual(30, result.config.auto_refresh_minutes)
        self.assertEqual((), result.warnings)
        self.assertEqual(
            3,
            sum(not item.auto_eligible for item in result.config.cicadas),
        )
        self.assertEqual(
            ["dawn", "morning", "afternoon", "dusk", "night"],
            [period.id for period in result.config.day_periods],
        )
        self.assertTrue(all(item.media.is_file() for item in result.config.cicadas))

    def test_seasons_cover_each_month_once(self) -> None:
        config = load_config(PROJECT_ROOT / "config.toml").config
        months = [
            month
            for season_months in config.seasons.values()
            for month in season_months
        ]
        self.assertEqual(list(range(1, 13)), sorted(months))


if __name__ == "__main__":
    unittest.main()
