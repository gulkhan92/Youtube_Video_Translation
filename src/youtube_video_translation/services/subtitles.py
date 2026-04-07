from __future__ import annotations

import re
from pathlib import Path

from youtube_video_translation.schemas import Segment


TIMESTAMP_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(?P<end>\d{2}:\d{2}:\d{2}[,.]\d{3})"
)


def _to_seconds(value: str) -> float:
    hours, minutes, seconds = value.replace(",", ".").split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


class SubtitleParser:
    def parse(self, file_path: Path) -> list[Segment]:
        suffix = file_path.suffix.lower()
        if suffix in {".srt", ".vtt"}:
            return self._parse_timed(file_path.read_text(encoding="utf-8"))
        if suffix == ".txt":
            lines = [line.strip() for line in file_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            return [Segment(start=float(index * 5), end=float((index + 1) * 5), text=line) for index, line in enumerate(lines)]
        raise ValueError(f"Unsupported transcript format: {file_path.suffix}")

    def write_srt(self, segments: list[Segment], output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        lines: list[str] = []
        for index, segment in enumerate(segments, start=1):
            lines.extend(
                [
                    str(index),
                    f"{self._format_timestamp(segment.start)} --> {self._format_timestamp(segment.end)}",
                    segment.text.strip(),
                    "",
                ]
            )
        output_path.write_text("\n".join(lines), encoding="utf-8")
        return output_path

    def _parse_timed(self, content: str) -> list[Segment]:
        lines = content.replace("\ufeff", "").splitlines()
        segments: list[Segment] = []
        current_text: list[str] = []
        start = end = None

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                if start is not None and end is not None and current_text:
                    segments.append(Segment(start=start, end=end, text=" ".join(current_text).strip()))
                current_text = []
                start = end = None
                continue

            if line.isdigit():
                continue

            match = TIMESTAMP_RE.match(line)
            if match:
                start = _to_seconds(match.group("start"))
                end = _to_seconds(match.group("end"))
                continue

            current_text.append(line)

        if start is not None and end is not None and current_text:
            segments.append(Segment(start=start, end=end, text=" ".join(current_text).strip()))

        return [segment for segment in segments if segment.text]

    def _format_timestamp(self, value: float) -> str:
        hours = int(value // 3600)
        minutes = int((value % 3600) // 60)
        seconds = value % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:06.3f}".replace(".", ",")

