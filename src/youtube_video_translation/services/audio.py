from __future__ import annotations

import math
import subprocess
from pathlib import Path

from pydub import AudioSegment

from youtube_video_translation.schemas import Segment


class AudioTimelineBuilder:
    def fit_segment_to_duration(self, source_path: Path, target_duration_seconds: float, output_path: Path) -> Path:
        current_duration = len(AudioSegment.from_file(source_path)) / 1000.0
        if current_duration <= 0:
            raise ValueError(f"Generated audio is empty: {source_path}")

        speed_ratio = current_duration / max(target_duration_seconds, 0.1)
        adjusted_path = output_path.with_name(f"{output_path.stem}-adjusted.wav")

        if abs(speed_ratio - 1.0) > 0.08:
            atempo_filters = self._build_atempo_chain(speed_ratio)
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(source_path),
                "-filter:a",
                atempo_filters,
                str(adjusted_path),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            source_path = adjusted_path

        segment_audio = AudioSegment.from_file(source_path)
        target_duration_ms = int(target_duration_seconds * 1000)
        if len(segment_audio) > target_duration_ms:
            segment_audio = segment_audio[:target_duration_ms]
        elif len(segment_audio) < target_duration_ms:
            segment_audio += AudioSegment.silent(duration=target_duration_ms - len(segment_audio))

        output_path.parent.mkdir(parents=True, exist_ok=True)
        segment_audio.export(output_path, format="wav")
        return output_path

    def build_timeline(
        self,
        segments: list[Segment],
        aligned_audio_paths: list[Path],
        total_duration_seconds: float,
        output_path: Path,
    ) -> Path:
        base = AudioSegment.silent(duration=int(math.ceil(total_duration_seconds * 1000)))
        for segment, audio_path in zip(segments, aligned_audio_paths, strict=True):
            clip = AudioSegment.from_file(audio_path)
            base = base.overlay(clip, position=int(segment.start * 1000))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        base.export(output_path, format="wav")
        return output_path

    def mux_video(self, video_path: Path, audio_path: Path, output_path: Path) -> Path:
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(output_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return output_path

    def _build_atempo_chain(self, speed_ratio: float) -> str:
        factors: list[str] = []
        remaining = speed_ratio
        while remaining > 2.0:
            factors.append("atempo=2.0")
            remaining /= 2.0
        while remaining < 0.5:
            factors.append("atempo=0.5")
            remaining /= 0.5
        factors.append(f"atempo={remaining:.5f}")
        return ",".join(factors)

