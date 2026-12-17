"""Optional local microphone input adapter backed by PyAudio."""

import asyncio
from collections.abc import AsyncIterator


class MicrophoneAudioSource:
    """Read mono signed 16-bit frames from a configured local microphone."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_frames: int = 4000,
        input_device_index: int | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_frames = chunk_frames
        self.input_device_index = input_device_index

    async def frames(self) -> AsyncIterator[bytes]:
        try:
            import pyaudio
        except ImportError as exc:
            raise RuntimeError(
                "Microphone support is not installed. Install voice support with: uv sync --extra voice"
            ) from exc

        audio = pyaudio.PyAudio()
        stream = None
        try:
            stream = audio.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.input_device_index,
                frames_per_buffer=self.chunk_frames,
            )
            while True:
                frame = await asyncio.to_thread(
                    stream.read, self.chunk_frames, exception_on_overflow=False
                )
                yield frame
        finally:
            if stream is not None:
                stream.stop_stream()
                stream.close()
            audio.terminate()
