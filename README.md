# YouTube Video Translation

Modular YouTube video translation pipeline with two entrypoints:

- `main.py` for CLI usage
- `app.py` for the Streamlit frontend

## What it does

1. Downloads a YouTube video and extracts the original audio.
2. Uses a provided subtitle/transcript file when available, otherwise transcribes with Whisper Small through `faster-whisper`.
3. Translates segment text into the user-selected target language with open-source Hugging Face models.
4. Clones the source speaker style with Coqui XTTS-v2 and synthesizes translated segment audio.
5. Forces each synthesized segment onto the original timeline and muxes the translated dub back into the video with aligned timestamps.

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

## Notes

- Translation first tries a MarianMT pair model like `Helsinki-NLP/opus-mt-en-es`. If unavailable, it falls back to `facebook/nllb-200-distilled-600M`.
- XTTS voice cloning uses a short source-audio excerpt as the speaker reference.
- The output audio replaces the original soundtrack by default. You can extend the muxing step to retain low-volume background audio if needed.

