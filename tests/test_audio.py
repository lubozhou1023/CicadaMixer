from datetime import time
from pathlib import Path
import threading
import unittest

import numpy as np

from cicada_mixer.audio import CHANNELS, DecodedTrack, pcm_mixer
from cicada_mixer.domain import CallingWindow, Cicada


def make_cicada(item_id: str, volume: int = 100) -> Cicada:
    return Cicada(
        id=item_id,
        display_order=0,
        enabled=True,
        auto_eligible=True,
        auto_priority=1,
        common_name_zh=item_id,
        scientific_name=item_id,
        media=Path(__file__),
        volume=volume,
        active_months=(1,),
        peak_months=(),
        calling_windows=(
            CallingWindow(start=time(0, 0), end=time(23, 59)),
        ),
        evidence_level="high",
        evidence_note="test",
        source_ids=(),
    )


class MixerTests(unittest.TestCase):
    def test_pcm_mixer_returns_requested_frame_count(self) -> None:
        samples = np.array([1000, -1000, 2000, -2000], dtype=np.int16)
        track = DecodedTrack(make_cicada("one"), samples)
        stream = pcm_mixer([track], threading.Event())
        next(stream)
        output = stream.send(5)
        self.assertEqual(5 * CHANNELS * 2, len(output))

    def test_pcm_mixer_loops_source(self) -> None:
        samples = np.array([1000, -1000], dtype=np.int16)
        track = DecodedTrack(make_cicada("one"), samples)
        stream = pcm_mixer([track], threading.Event())
        next(stream)
        output = np.frombuffer(stream.send(3), dtype=np.int16)
        np.testing.assert_array_equal(
            np.array([1000, -1000, 1000, -1000, 1000, -1000], dtype=np.int16),
            output,
        )

    def test_two_tracks_are_attenuated(self) -> None:
        first = DecodedTrack(
            make_cicada("one"), np.array([10000, 10000], dtype=np.int16)
        )
        second = DecodedTrack(
            make_cicada("two"), np.array([10000, 10000], dtype=np.int16)
        )
        stream = pcm_mixer([first, second], threading.Event())
        next(stream)
        output = np.frombuffer(stream.send(1), dtype=np.int16)
        self.assertTrue(np.all(output > 14000))
        self.assertTrue(np.all(output < 14200))


if __name__ == "__main__":
    unittest.main()

