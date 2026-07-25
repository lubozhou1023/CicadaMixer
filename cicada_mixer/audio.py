from __future__ import annotations

import logging
import math
import threading
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass

import av
import miniaudio
import numpy as np

from .domain import Cicada

LOGGER = logging.getLogger(__name__)
SAMPLE_RATE = 44_100
CHANNELS = 2


class AudioError(RuntimeError):
    """An audio decoding or output error."""


@dataclass(frozen=True, slots=True)
class DecodedTrack:
    cicada: Cicada
    samples: np.ndarray


@dataclass(frozen=True, slots=True)
class PlaybackResult:
    playing: tuple[Cicada, ...]
    failures: tuple[str, ...]


class MixerEngine:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._generation = 0
        self._device: miniaudio.PlaybackDevice | None = None
        self._stop_event: threading.Event | None = None
        self._closed = False

    def play_async(
        self,
        cicadas: Sequence[Cicada],
        *,
        on_ready: Callable[[PlaybackResult], None],
        on_error: Callable[[str], None],
    ) -> None:
        with self._lock:
            if self._closed:
                on_error("播放器已经关闭。")
                return
            self._generation += 1
            generation = self._generation
            self._stop_locked()

        worker = threading.Thread(
            target=self._prepare_and_play,
            args=(generation, tuple(cicadas), on_ready, on_error),
            name=f"cicada-audio-{generation}",
            daemon=True,
        )
        worker.start()

    def stop(self) -> None:
        with self._lock:
            self._generation += 1
            self._stop_locked()

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._generation += 1
            self._stop_locked()

    def _prepare_and_play(
        self,
        generation: int,
        cicadas: tuple[Cicada, ...],
        on_ready: Callable[[PlaybackResult], None],
        on_error: Callable[[str], None],
    ) -> None:
        tracks: list[DecodedTrack] = []
        failures: list[str] = []
        try:
            for cicada in cicadas:
                if not self._is_current(generation):
                    return
                try:
                    tracks.append(
                        DecodedTrack(cicada=cicada, samples=decode_audio(cicada))
                    )
                except Exception as exc:
                    LOGGER.exception("Failed to decode %s", cicada.media)
                    failures.append(f"{cicada.common_name_zh}：{exc}")

            if not self._is_current(generation):
                return
            if not tracks:
                detail = "；".join(failures) if failures else "没有轨道。"
                on_error(f"没有可播放的音轨：{detail}")
                return

            stop_event = threading.Event()
            device = miniaudio.PlaybackDevice(
                output_format=miniaudio.SampleFormat.SIGNED16,
                nchannels=CHANNELS,
                sample_rate=SAMPLE_RATE,
                buffersize_msec=120,
                app_name="CicadaMixer",
            )
            stream = pcm_mixer(tracks, stop_event)
            next(stream)
            device.start(stream)

            with self._lock:
                if (
                    self._closed
                    or generation != self._generation
                ):
                    stop_event.set()
                    device.stop()
                    device.close()
                    return
                self._device = device
                self._stop_event = stop_event
            on_ready(
                PlaybackResult(
                    playing=tuple(track.cicada for track in tracks),
                    failures=tuple(failures),
                )
            )
        except Exception as exc:
            LOGGER.exception("Failed to start audio output")
            if self._is_current(generation):
                on_error(f"无法启动音频输出：{exc}")

    def _is_current(self, generation: int) -> bool:
        with self._lock:
            return not self._closed and generation == self._generation

    def _stop_locked(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()
            self._stop_event = None
        if self._device is not None:
            try:
                self._device.stop()
            finally:
                self._device.close()
                self._device = None


def decode_audio(cicada: Cicada) -> np.ndarray:
    chunks: list[np.ndarray] = []
    try:
        with av.open(str(cicada.media)) as container:
            if not container.streams.audio:
                raise AudioError("文件没有音轨")
            stream = container.streams.audio[0]
            resampler = av.AudioResampler(
                format="s16", layout="stereo", rate=SAMPLE_RATE
            )
            for frame in container.decode(stream):
                for converted in resampler.resample(frame):
                    chunks.append(
                        converted.to_ndarray().reshape(-1).astype(
                            np.int16, copy=False
                        )
                    )
            for converted in resampler.resample(None):
                chunks.append(
                    converted.to_ndarray().reshape(-1).astype(
                        np.int16, copy=False
                    )
                )
    except AudioError:
        raise
    except Exception as exc:
        raise AudioError(str(exc)) from exc
    if not chunks:
        raise AudioError("音轨无法解码出 PCM 数据")
    samples = np.concatenate(chunks)
    if samples.size % CHANNELS:
        samples = samples[: samples.size - (samples.size % CHANNELS)]
    if samples.size == 0:
        raise AudioError("音轨为空")
    return np.ascontiguousarray(samples)


def pcm_mixer(
    tracks: Sequence[DecodedTrack], stop_event: threading.Event
) -> Generator[bytes, int, None]:
    if not tracks:
        raise ValueError("至少需要一个轨道。")
    positions = [0] * len(tracks)
    frame_count = yield b""
    attenuation = 1.0 / math.sqrt(len(tracks))
    while not stop_event.is_set():
        required_samples = max(1, frame_count) * CHANNELS
        mixed = np.zeros(required_samples, dtype=np.float32)
        for index, track in enumerate(tracks):
            source = track.samples
            output_offset = 0
            position = positions[index]
            gain = (track.cicada.volume / 100.0) * attenuation
            while output_offset < required_samples:
                amount = min(
                    required_samples - output_offset,
                    source.size - position,
                )
                mixed[output_offset : output_offset + amount] += (
                    source[position : position + amount].astype(
                        np.float32, copy=False
                    )
                    * gain
                )
                output_offset += amount
                position = (position + amount) % source.size
            positions[index] = position
        np.clip(mixed, -32768.0, 32767.0, out=mixed)
        frame_count = yield mixed.astype(np.int16).tobytes()
