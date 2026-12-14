import io
import os
import time
import wave
import tempfile
import streamlit as st

from google import genai
from google.genai import types
from moviepy import VideoFileClip, AudioFileClip, vfx

# PAGE CONFIG
st.set_page_config(
    page_title="AI Movie Recap Pro",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 AI MOVIE RECAP PRO")
st.subheader("Automatic Myanmar Movie Recap")

# SETTINGS
MODEL = "gemini-3.8-flash"
TTS_MODEL = "gemini-3.8-flash-tts"

MAX_UPLOAD_SIZE = 200 * 1024 * 1024

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = None

# SESSION STATE
defaults = {
    "recap_script": None,
    "voice_bytes": None,
    "mp4_output": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# GEMINI CLIENT
def get_client():
    if not API_KEY:
        raise ValueError("Gemini API Key မတွေ့ပါ။")

    return genai.Client(api_key=API_KEY)

# GEMINI RETRY
def generate_with_retry(client, model, contents):

    for attempt in range(4):
        try:
            return client.models.generate_content(
                model=model,
                contents=contents
            )

        except Exception as e:
            error = str(e).upper()

            temporary = any(x in error for x in [
                "503", "UNAVAILABLE",
                "429", "RESOURCE_EXHAUSTED",
                "500", "INTERNAL"
            ])

            if not temporary or attempt == 3:
                raise

            time.sleep(5 * (2 ** attempt))# GEMINI MYANMAR TTS
def generate_myanmar_tts(text):
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )

    response = client.models.generate_content(
        model="gemini-3.8-flash-tts",
        contents=(
            "Speak the following Burmese text naturally. "
            "Use a deep, calm, mature male movie narrator voice. "
            "Speak slowly and clearly with cinematic emotion. "
            "Text: " + text
        ),
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Kore"
                    )
                )
            )
        )
    )

    for part in response.parts:
        if part.inline_data and part.inline_data.data:
            return part.inline_data.data

    raise Exception("Gemini TTS မှ အသံဖိုင် မရရှိပါ။")
