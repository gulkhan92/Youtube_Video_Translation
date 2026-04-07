from __future__ import annotations

import logging
import shutil
from pathlib import Path

from youtube_video_translation.config import settings
from youtube_video_translation.schemas import PipelineRequest, PipelineResult, Segment
from youtube_video_translation.services.audio import AudioTimelineBuilder
from youtube_video_translation.services.downloader import VideoDownloader
from youtube_video_translation.services.subtitles import SubtitleParser
from youtube_video_translation.services.transcriber import WhisperTranscriber
from youtube_video_translation.services.translator import TextTranslator
from youtube_video_translation.services.tts import VoiceCloner


LOGGER = logging.getLogger(__name__)


class TranslationPipeline:
    def __init__(self) -> None:
        self.downloader = VideoDownloader()
        self.subtitle_parser = SubtitleParser()
        self.transcriber = WhisperTranscriber()
        self.translator = TextTranslator()
        self.voice_cloner = VoiceCloner()
        self.timeline_builder = AudioTimelineBuilder()

    def run(self, request: PipelineRequest) -> PipelineResult:
        working_dir = request.output_dir or (settings.artifacts_dir / self._slugify(request.url))
        working_dir.mkdir(parents=True, exist_ok=True)

        LOGGER.info("Downloading video and extracting audio")
        media = self.downloader.download(request.url, working_dir / "download")

        LOGGER.info("Preparing transcript")
        source_segments = self._load_or_transcribe(request, media.audio_path)
        transcript_path = self.subtitle_parser.write_srt(source_segments, working_dir / "transcripts" / "source.srt")

        LOGGER.info("Translating transcript to %s", request.target_language)
        translated_segments = self.translator.translate_segments(
            source_segments,
            source_language_code=request.source_language_code,
            target_language_code=request.target_language_code,
        )
        translated_transcript_path = self.subtitle_parser.write_srt(
            translated_segments,
            working_dir / "transcripts" / f"translated-{request.target_language_code}.srt",
        )

        LOGGER.info("Building reference voice")
        speaker_reference = self.voice_cloner.build_reference_voice(media.audio_path, working_dir)

        LOGGER.info("Synthesizing translated speech")
        raw_segment_paths = self._synthesize_segments(translated_segments, request.target_language_code, speaker_reference, working_dir)

        LOGGER.info("Aligning translated speech to source timestamps")
        aligned_paths = self._align_segments(translated_segments, raw_segment_paths, working_dir)

        LOGGER.info("Composing final dubbed track")
        dubbed_audio_path = self.timeline_builder.build_timeline(
            translated_segments,
            aligned_paths,
            total_duration_seconds=media.duration or translated_segments[-1].end,
            output_path=working_dir / "outputs" / "dubbed_audio.wav",
        )

        LOGGER.info("Muxing translated audio into final video")
        output_video_path = self.timeline_builder.mux_video(
            media.video_path,
            dubbed_audio_path,
            working_dir / "outputs" / f"{media.video_path.stem}-translated-{request.target_language_code}.mp4",
        )

        if not request.keep_intermediate:
            self._cleanup_intermediate(working_dir)

        return PipelineResult(
            working_dir=working_dir,
            video_path=media.video_path,
            dubbed_audio_path=dubbed_audio_path,
            output_video_path=output_video_path,
            transcript_path=transcript_path,
            translated_transcript_path=translated_transcript_path,
        )

    def _load_or_transcribe(self, request: PipelineRequest, audio_path: Path) -> list[Segment]:
        if request.transcript_file is not None:
            return self.subtitle_parser.parse(request.transcript_file)
        return self.transcriber.transcribe(str(audio_path), request.source_language_code)

    def _synthesize_segments(
        self,
        segments: list[Segment],
        target_language_code: str,
        speaker_reference: Path,
        working_dir: Path,
    ) -> list[Path]:
        segment_dir = working_dir / "tts_segments"
        paths: list[Path] = []
        for index, segment in enumerate(segments, start=1):
            output_path = segment_dir / f"segment_{index:04d}.wav"
            self.voice_cloner.synthesize_segment(
                text=segment.text,
                target_language_code=target_language_code,
                speaker_wav=speaker_reference,
                output_path=output_path,
            )
            paths.append(output_path)
        return paths

    def _align_segments(self, segments: list[Segment], raw_paths: list[Path], working_dir: Path) -> list[Path]:
        aligned_dir = working_dir / "aligned_segments"
        aligned_paths: list[Path] = []
        for index, (segment, path) in enumerate(zip(segments, raw_paths, strict=True), start=1):
            aligned_path = aligned_dir / f"segment_{index:04d}.wav"
            self.timeline_builder.fit_segment_to_duration(path, segment.duration, aligned_path)
            aligned_paths.append(aligned_path)
        return aligned_paths

    def _cleanup_intermediate(self, working_dir: Path) -> None:
        for name in ["tts_segments", "aligned_segments", "download"]:
            path = working_dir / name
            if path.exists():
                shutil.rmtree(path)

    def _slugify(self, value: str) -> str:
        allowed = [character.lower() if character.isalnum() else "-" for character in value]
        slug = "".join(allowed).strip("-")
        return slug[:80] or "run"
