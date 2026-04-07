# YouTube Video Translation

Production-oriented YouTube video translation and dubbing pipeline with two entrypoints:

- `main.py` for CLI usage
- `app.py` for the Streamlit frontend

The project downloads a YouTube video, generates or ingests a transcript, translates the text into a user-selected target language, synthesizes a dubbed voice track with voice cloning, aligns that audio to the original segment timestamps, and remuxes the translated soundtrack into a new video file.

## Models Used

This repository uses the following models in the current implementation:

- Speech transcription: `faster-whisper` running OpenAI Whisper `small`
- Primary text translation: Helsinki-NLP MarianMT pair models, for example `Helsinki-NLP/opus-mt-en-es`
- Fallback text translation: `facebook/nllb-200-distilled-600M`
- Text-to-speech with voice cloning: Coqui TTS `tts_models/multilingual/multi-dataset/xtts_v2`

### Which translation model is actually used?

The code first attempts to load a direct MarianMT model for the selected language pair using this pattern:

- `Helsinki-NLP/opus-mt-{source_language_code}-{target_language_code}`

Examples:

- English to Spanish: `Helsinki-NLP/opus-mt-en-es`
- English to French: `Helsinki-NLP/opus-mt-en-fr`

If a MarianMT checkpoint for the requested pair is not available or fails to load, the pipeline automatically falls back to:

- `facebook/nllb-200-distilled-600M`

This behavior is implemented in [translator.py](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/services/translator.py).

## Technical Process

The end-to-end flow is implemented in [pipeline.py](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/services/pipeline.py).

1. Video download and audio extraction
The application uses `yt-dlp` to download the source YouTube video in MP4 format. It then uses `ffmpeg` to extract a mono `24 kHz` WAV file from the original audio track.

2. Transcript acquisition
If the user uploads a transcript or subtitle file, that file is parsed and used as the source timing reference. If no transcript is provided, the extracted WAV file is transcribed with Whisper `small` through `faster-whisper`. Each transcript segment contains:

- segment start time
- segment end time
- segment text

3. Text-to-text translation
The transcript is translated segment by segment into the selected target language. The translation layer first tries a direct MarianMT model such as `Helsinki-NLP/opus-mt-en-es`. If a direct pair is unavailable, it uses `facebook/nllb-200-distilled-600M` with explicit source and target language tokens.

4. Speaker reference generation
Before synthesis, the system extracts a short reference clip from the original source audio. This clip is used by XTTS-v2 as the `speaker_wav` input so the generated dub approximates the original speaker identity and speaking style.

5. Dub generation with voice cloning
Each translated transcript segment is synthesized independently with Coqui XTTS-v2. This produces one WAV file per translated segment. Segment-level synthesis is important because the original timing must be preserved later during assembly.

6. Timing alignment
Raw TTS output rarely matches the exact duration of the original speech. The pipeline therefore aligns every synthesized segment to the original segment duration by:

- measuring the generated segment length
- computing a speed ratio against the original segment duration
- applying `ffmpeg` `atempo` filters when the generated speech is too fast or too slow
- trimming or padding with silence so the final segment length exactly matches the original time window

This logic is implemented in [audio.py](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/services/audio.py).

7. Timeline reconstruction
After alignment, the pipeline creates a silent base track for the full video duration and overlays each translated segment at its original start timestamp. This reconstructs a complete dubbed soundtrack with the same segment boundaries as the original transcript.

8. Video remuxing
The final dubbed WAV file is embedded into the output video with `ffmpeg`. The video stream is copied without re-encoding, and the newly generated dubbed audio is encoded to AAC and mapped as the output audio track. In practical terms, the command behavior is:

- keep the original video frames
- replace the original audio stream with the new translated dub
- stop output at the shorter of the video stream or dubbed audio stream

This remuxing step is implemented in the `mux_video()` function in [audio.py](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/services/audio.py).

## Repository Structure

- [main.py](/Users/dev/Documents/Youtube_Video_Translation/main.py): CLI entrypoint
- [app.py](/Users/dev/Documents/Youtube_Video_Translation/app.py): Streamlit entrypoint
- [/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/services](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/services): service modules for each pipeline stage
- [schemas.py](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/schemas.py): shared request, result, and segment data structures
- [config.py](/Users/dev/Documents/Youtube_Video_Translation/src/youtube_video_translation/config.py): environment-driven runtime settings

## Recommended environment

Use Python `3.11`. `TTS` and some ML dependencies are not reliably available on Python `3.14`.

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
cp .env.example .env
```

Optional system dependency:

```bash
brew install ffmpeg
```

Set runtime configuration:

```bash
cp .env.example .env
```

## CLI usage

```bash
python main.py run \
  --url "https://www.youtube.com/watch?v=VIDEO_ID" \
  --target-language "Spanish" \
  --target-language-code "es"
```

With an existing transcript:

```bash
python main.py run \
  --url "https://www.youtube.com/watch?v=VIDEO_ID" \
  --target-language "French" \
  --target-language-code "fr" \
  --transcript-file /absolute/path/to/subtitles.srt
```

## Streamlit usage

```bash
streamlit run app.py
```

## Output Artifacts

The pipeline writes intermediate and final artifacts into the configured `artifacts/` directory:

- downloaded source video
- extracted source audio
- source transcript in SRT format
- translated transcript in SRT format
- per-segment synthesized WAV files
- duration-aligned segment WAV files
- final dubbed WAV track
- final translated MP4 video

## Current Implementation Notes

- The current muxing strategy replaces the original audio track rather than mixing against original background music or ambience.
- XTTS-v2 runs on CPU in the current implementation. For production-scale throughput, GPU execution and queue-based job orchestration should be added.
- Translation quality depends on available MarianMT pair models and the fallback NLLB model for unsupported language pairs.
