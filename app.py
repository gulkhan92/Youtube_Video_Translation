from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from youtube_video_translation.streamlit_app import render


if __name__ == "__main__":
    render()
