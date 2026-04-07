from __future__ import annotations

import subprocess
from pathlib import Path

from TTS.api import TTS

from youtube_video_translation.config import settings


class VoiceCloner:
    def __init__(self) -> None:
        self._tts: TTS | None = None

    @property
    def tts(self) -> TTS:
        if self._tts is None:
            self._tts = TTS(settings.xtts_model_name).to("cpu")
        return self._tts

    def build_reference_voice(self, source_audio_path: Path, working_dir: Path) -> Path:
        reference_path = working_dir / "speaker_reference.wav"
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(source_audio_path),
            "-ss",
            "00:00:05",
            "-t",
            "20",
            "-ac",
            "1",
            "-ar",
            "24000",
            str(reference_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return reference_path

    def synthesize_segment(
        self,
        text: str,
        target_language_code: str,
        speaker_wav: Path,
        output_path: Path,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.tts.tts_to_file(
            text=text,
            speaker_wav=str(speaker_wav),
            language=target_language_code,
            file_path=str(output_path),
        )
        return output_path

