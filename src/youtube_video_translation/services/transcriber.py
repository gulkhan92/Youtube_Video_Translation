from __future__ import annotations

from faster_whisper import WhisperModel
import torch

from youtube_video_translation.config import settings
from youtube_video_translation.schemas import Segment


class WhisperTranscriber:
    def __init__(self) -> None:
        self._model: WhisperModel | None = None

    @property
    def model(self) -> WhisperModel:
        if self._model is None:
            if settings.device == "auto":
                device = "cuda" if torch.cuda.is_available() else "cpu"
                compute_type = settings.compute_type if device == "cuda" else "int8"
            else:
                device = settings.device
                compute_type = settings.compute_type
            self._model = WhisperModel(
                settings.whisper_model_size,
                device=device,
                compute_type=compute_type,
            )
        return self._model

    def transcribe(self, audio_path: str, source_language_code: str) -> list[Segment]:
        segments, _ = self.model.transcribe(
            audio_path,
            language=source_language_code,
            vad_filter=True,
            beam_size=5,
            word_timestamps=False,
        )
        return [
            Segment(start=float(segment.start), end=float(segment.end), text=segment.text.strip())
            for segment in segments
            if segment.text.strip()
        ]
