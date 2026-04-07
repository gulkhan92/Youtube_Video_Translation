from __future__ import annotations

from pathlib import Path

import typer

from youtube_video_translation.logging_utils import configure_logging
from youtube_video_translation.schemas import PipelineRequest
from youtube_video_translation.services.pipeline import TranslationPipeline


app = typer.Typer(help="Translate and dub YouTube videos.")


@app.command()
def run(
    url: str = typer.Option(..., help="YouTube video URL."),
    source_language_code: str = typer.Option("en", help="Source language code, for example en."),
    target_language: str = typer.Option(..., help="Target language display name."),
    target_language_code: str = typer.Option(..., help="Target language code, for example es."),
    transcript_file: Path | None = typer.Option(None, exists=True, file_okay=True, dir_okay=False, readable=True),
    output_dir: Path | None = typer.Option(None, help="Optional output directory."),
) -> None:
    configure_logging()
    result = TranslationPipeline().run(
        PipelineRequest(
            url=url,
            source_language_code=source_language_code,
            target_language=target_language,
            target_language_code=target_language_code,
            transcript_file=transcript_file,
            output_dir=output_dir,
        )
    )
    typer.echo(f"Output video: {result.output_video_path}")
    typer.echo(f"Dubbed audio: {result.dubbed_audio_path}")
    typer.echo(f"Transcript: {result.transcript_path}")
    typer.echo(f"Translated transcript: {result.translated_transcript_path}")

