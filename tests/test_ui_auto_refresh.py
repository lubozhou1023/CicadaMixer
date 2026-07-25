import os
from datetime import datetime
from pathlib import Path
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from cicada_mixer.audio import PlaybackResult
from cicada_mixer.config import load_config
from cicada_mixer.ui import MODE_AUTO, MainWindow


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class FakeAudio:
    def __init__(self) -> None:
        self.play_calls: list[tuple] = []
        self.stop_count = 0
        self.closed = False

    def play_async(self, cicadas, *, on_ready, on_error) -> None:
        selected = tuple(cicadas)
        self.play_calls.append(selected)
        on_ready(PlaybackResult(playing=selected, failures=()))

    def stop(self) -> None:
        self.stop_count += 1

    def close(self) -> None:
        self.closed = True


class AutoRefreshUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.config = load_config(PROJECT_ROOT / "config.toml").config

    def setUp(self) -> None:
        self.audio = FakeAudio()
        self.window = MainWindow(self.config, self.audio)
        self.now = datetime(2026, 7, 24, 10, 7).astimezone()
        self.window._now = lambda: self.now
        self.window.mode_combo.setCurrentIndex(
            self.window.mode_combo.findData(MODE_AUTO)
        )

    def tearDown(self) -> None:
        self.window.close()

    def test_play_arms_wall_clock_refresh(self) -> None:
        self.window._play()
        self.assertTrue(self.window.auto_session_active)
        self.assertTrue(self.window.auto_refresh_timer.isActive())
        self.assertEqual(1, len(self.audio.play_calls))
        self.assertEqual(10, self.window.next_refresh_at.hour)
        self.assertEqual(30, self.window.next_refresh_at.minute)

    def test_unchanged_selection_does_not_restart_audio(self) -> None:
        self.window._play()
        self.window._on_auto_refresh()
        self.assertEqual(1, len(self.audio.play_calls))
        self.assertTrue(self.window.auto_refresh_timer.isActive())

    def test_empty_update_stops_sound_but_keeps_session(self) -> None:
        self.window._play()
        self.window._automatic_selection = lambda moment: ()
        self.window._on_auto_refresh()
        self.assertGreaterEqual(self.audio.stop_count, 1)
        self.assertTrue(self.window.auto_session_active)
        self.assertTrue(self.window.auto_refresh_timer.isActive())

    def test_stop_cancels_future_refresh(self) -> None:
        self.window._play()
        self.window._stop()
        self.assertFalse(self.window.auto_session_active)
        self.assertFalse(self.window.auto_refresh_timer.isActive())
        self.assertEqual("已停止", self.window.status_label.text())


if __name__ == "__main__":
    unittest.main()

