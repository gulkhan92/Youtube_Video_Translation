from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from youtube_video_translation.logging_utils import configure_logging
from youtube_video_translation.schemas import PipelineRequest
from youtube_video_translation.services.pipeline import TranslationPipeline


LANGUAGE_OPTIONS = {
    "Arabic": "ar",
    "French": "fr",
    "German": "de",
    "Hindi": "hi",
    "Italian": "it",
    "Japanese": "ja",
    "Portuguese": "pt",
    "Spanish": "es",
    "Turkish": "tr",
}


def render() -> None:
    configure_logging()
    st.set_page_config(page_title="YouTube Video Translation", layout="wide")
    st.title("YouTube Video Translation")
    st.write("Translate, dub, and remux a YouTube video with open-source models.")

    with st.form("translation-form"):
        url = st.text_input("YouTube URL")
        source_language_code = st.text_input("Source language code", value="en")
        target_language = st.selectbox("Target language", options=list(LANGUAGE_OPTIONS))
        transcript_upload = st.file_uploader("Optional transcript (.srt, .vtt, .txt)", type=["srt", "vtt", "txt"])
        submitted = st.form_submit_button("Translate Video")

    if not submitted:
        return

    if not url.strip():
        st.error("A YouTube URL is required.")
        return

    transcript_path = None
    if transcript_upload is not None:
        upload_dir = Path(tempfile.mkdtemp(prefix="yvt-upload-"))
        transcript_path = upload_dir / transcript_upload.name
        transcript_path.write_bytes(transcript_upload.getbuffer())

    request = PipelineRequest(
        url=url.strip(),
        source_language_code=source_language_code.strip() or "en",
        target_language=target_language,
        target_language_code=LANGUAGE_OPTIONS[target_language],
        transcript_file=transcript_path,
    )

    with st.spinner("Processing video. This can take several minutes on CPU."):
        result = TranslationPipeline().run(request)

    st.success("Translation completed.")
    st.video(str(result.output_video_path))
    with open(result.output_video_path, "rb") as handle:
        st.download_button("Download translated video", handle, file_name=result.output_video_path.name)
    st.write(f"Transcript: `{result.transcript_path}`")
    st.write(f"Translated transcript: `{result.translated_transcript_path}`")

