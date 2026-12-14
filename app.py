import io
import os
import re
import time
import wave
import tempfile
import streamlit as st

from google import genai
from google.genai import types

from moviepy import (
    VideoFileClip,
    AudioFileClip,
    CompositeVideoClip
)

# =================================
# PAGE CONFIG
# =================================

st.set_page_config(
    page_title="AI Movie Recap Pro",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 AI MOVIE RECAP PRO")
st.subheader("Myanmar Movie Recap Generator")

# =================================
# SETTINGS
# =================================

MODEL = "gemini-3.5-flash-lite"
TTS_MODEL = "gemini-3.8-flash-tts"

MAX_UPLOAD_SIZE = 200 * 1024 * 1024

# =================================
# API KEY
# =================================

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = None

# =================================
# SESSION STATE
# =================================

defaults = {
    "recap_script": None,
    "voice_bytes": None,
    "mp4_output": None,
    "subtitle_text": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =================================
# GEMINI CLIENT
# =================================

def get_client():

    if not API_KEY:
        raise ValueError(
            "GEMINI_API_KEY မတွေ့ပါ။"
        )

    return genai.Client(
        api_key=API_KEY
    )

# =================================
# GEMINI RETRY
# =================================

def generate_with_retry(
    client,
    model,
    contents
):

    for attempt in range(4):

        try:

            return client.models.generate_content(
                model=model,
                contents=contents
            )

        except Exception:

            if attempt == 3:
                raise
# =================================
# MOVIE RECAP SCRIPT GENERATOR
# =================================

def generate_recap_script(movie_file):

    client = get_client()

    prompt = """
    Analyze the uploaded movie video.

    Create an original Myanmar movie recap narration
    based only on the visible story content.

    Requirements:
    - Use natural Burmese language.
    - Make the narration engaging and cinematic.
    - Use clear storytelling.
    - Avoid inventing scenes or events.
    - Do not reproduce movie dialogue verbatim.
    - Summarize rather than reproduce the movie.
    - Make the narration suitable for YouTube.
    - Output Burmese narration only.
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=[
            prompt,
            movie_file
        ]
    )

    if not response.text:
        raise Exception(
            "Gemini မှ ဇာတ်ညွှန်း မရရှိပါ။"
        )

    return response.text.strip()


# =================================
# MYANMAR TTS
# =================================

def generate_myanmar_tts(text):

    client = get_client()

    response = client.models.generate_content(
        model=TTS_MODEL,
        contents=text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=
                    types.PrebuiltVoiceConfig(
                        voice_name="Kore"
                    )
                )
            )
        )
    )

    for part in response.parts:

        if (
            part.inline_data
            and part.inline_data.data
        ):

            return part.inline_data.data

    raise Exception(
        "Gemini TTS မှ အသံဖိုင် မရရှိပါ။"
    )


# =================================
# AUDIO TO WAV
# =================================

def save_audio_wav(audio_data, output_path):

    with wave.open(output_path, "wb") as wav_file:

        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(24000)

        wav_file.writeframes(audio_data)


# =================================
# SUBTITLE TEXT
# =================================

def create_subtitle_text(script):

    lines = [
        line.strip()
        for line in script.splitlines()
        if line.strip()
    ]

    return lines
            time.sleep(
                5 * (2 ** attempt)
            )
