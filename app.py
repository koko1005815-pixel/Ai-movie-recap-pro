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

            time.sleep(
                5 * (2 ** attempt)
            )
