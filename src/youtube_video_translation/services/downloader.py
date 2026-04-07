from __future__ import annotations

import json
import subprocess
from pathlib import Path

from youtube_video_translation.schemas import DownloadedMedia


class VideoDownloader:
    def download(self, url: str, output_dir: Path) -> DownloadedMedia:
        output_dir.mkdir(parents=True, exist_ok=True)
        template = str(output_dir / "%(title)s-%(id)s.%(ext)s")

        info_cmd = [
            "yt-dlp",
            "--dump-single-json",
            "--no-warnings",
            url,
        ]
        info = json.loads(subprocess.run(info_cmd, check=True, capture_output=True, text=True).stdout)

        video_cmd = [
            "yt-dlp",
            "-f",
            "bestvideo+bestaudio/best",
            "--merge-output-format",
            "mp4",
            "-o",
            template,
            url,
        ]
        subprocess.run(video_cmd, check=True)

        title = info.get("title", "video")
        video_id = info.get("id", "download")
        video_path = next(output_dir.glob(f"*{video_id}*.mp4"))
        audio_path = output_dir / f"{video_path.stem}.wav"

        audio_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "24000",
            str(audio_path),
        ]
        subprocess.run(audio_cmd, check=True, capture_output=True)

        return DownloadedMedia(
            video_path=video_path,
            audio_path=audio_path,
            title=title,
            duration=info.get("duration"),
        )

