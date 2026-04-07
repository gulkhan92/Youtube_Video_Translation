from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class Segment:
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass(slots=True)
class DownloadedMedia:
    video_path: Path
    audio_path: Path
    title: str
    duration: float | None


@dataclass(slots=True)
class PipelineRequest:
    url: str
    source_language_code: str
    target_language: str
    target_language_code: str
    transcript_file: Path | None = None
    output_dir: Path | None = None
    keep_intermediate: bool = True


@dataclass(slots=True)
class PipelineResult:
    working_dir: Path
    video_path: Path
    dubbed_audio_path: Path
    output_video_path: Path
    transcript_path: Path
    translated_transcript_path: Path

