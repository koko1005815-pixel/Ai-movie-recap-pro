import io
import os
import time
import wave
import tempfile
import streamlit as st

from google import genai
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

    client = get_client()

    response = client.models.generate_content(
        model=TTS_MODEL,
        contents=[{
            "role": "user",
            "parts": [{
                "text": text,
                "speech_metadata": {
                    "style": (
                        "Deep, calm, mature male narrator. "
                        "Cinematic storytelling. "
                        "Clear Burmese pronunciation. "
                        "Natural emotion. Steady pace."
                    )
                }
            }]
        }],
        config={
            "response_modalities": ["AUDIO"],
            "speech_config": {
                "voice_config": {
                    "voice": "Kore"
                }
            }
        }
    )

    for candidate in response.candidates:
        for part in candidate.content.parts:
            if part.inline_data and part.inline_data.data:
                return part.inline_data.data

    raise ValueError("Gemini TTS အသံဖိုင် မရရှိပါ။")


# SPLIT TEXT
def split_text(text, max_length=3000):

    chunks = []
    paragraphs = text.split("\n")
    current = ""

    for paragraph in paragraphs:

        if len(current) + len(paragraph) > max_length:
            if current.strip():
                chunks.append(current.strip())
            current = paragraph

        else:
            current += "\n" + paragraph

    if current.strip():
        chunks.append(current.strip())

    final_chunks = []

    for chunk in chunks:
        if len(chunk) <= max_length:
            final_chunks.append(chunk)
        else:
            for i in range(0, len(chunk), max_length):
                final_chunks.append(
                    chunk[i:i + max_length]
                )

    return final_chunks


# COMBINE WAV FILES
def combine_wav_files(audio_list):

    output = io.BytesIO()

    with wave.open(output, "wb") as final_wav:

        for index, audio_data in enumerate(audio_list):

            with wave.open(
                io.BytesIO(audio_data), "rb"
            ) as wav:

                params = wav.getparams()
                frames = wav.readframes(wav.getnframes())

                if index == 0:
                    final_wav.setparams(params)

                else:
                    if (
                        params.nchannels != 1
                        or params.sampwidth != 2
                        or params.framerate != 24000
                    ):
                        raise ValueError(
                            "TTS Audio Format မတူညီပါ။"
                        )

                final_wav.writeframes(frames)

    return output.getvalue()# SIDEBAR SETTINGS
st.sidebar.title("⚙️ Settings")

recap_style = st.sidebar.selectbox(
    "Recap Style",
    [
        "Cinematic Storytelling",
        "Suspense & Thriller",
        "Emotional Storytelling",
        "Action & Adventure"
    ]
)

st.sidebar.info("Maximum Movie Duration: 30 Minutes")


# VIDEO UPLOAD
st.header("📽️ Upload Your Movie")

movie = st.file_uploader(
    "Select Movie Video",
    type=["mp4", "mov"]
)

if movie:
    st.success(f"Selected: {movie.name}")
    st.video(movie)

    size_mb = movie.size / (1024 * 1024)
    st.write(f"File Size: {size_mb:.1f} MB")


# GENERATE RECAP
if st.button(
    "🚀 ANALYZE MOVIE & GENERATE RECAP",
    use_container_width=True
):

    st.session_state.recap_script = None
    st.session_state.voice_bytes = None
    st.session_state.mp4_output = None

    if not API_KEY:
        st.error("Gemini API Key မတွေ့ပါ။")

    elif not movie:
        st.warning("Movie Video Upload လုပ်ပါ။")

    elif movie.size > MAX_UPLOAD_SIZE:
        st.error("Maximum upload size is 200 MB.")

    else:

        client = None
        temp_path = None
        uploaded_file = None

        try:
            client = get_client()

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=os.path.splitext(movie.name)[1]
            ) as temp:

                temp.write(movie.getbuffer())
                temp_path = temp.name

            with st.status(
                "Uploading Movie...",
                expanded=True
            ) as status:

                uploaded_file = client.files.upload(
                    file=temp_path
                )

                start_time = time.time()

                while True:

                    uploaded_file = client.files.get(
                        name=uploaded_file.name
                    )

                    state = getattr(
                        uploaded_file.state,
                        "name",
                        str(uploaded_file.state)
                    ).upper()

                    if state == "ACTIVE":
                        break

                    if state == "FAILED":
                        raise Exception(
                            "Video processing failed."
                        )

                    if time.time() - start_time > 900:
                        raise Exception(
                            "Video processing timeout."
                        )

                    time.sleep(5)

                status.update(
                    label="Video processing completed!",
                    state="complete"
                )

            analysis_prompt = f"""
You are a professional movie recap writer.

Analyze this movie carefully.

Recap Style: {recap_style}

Write a detailed chronological movie recap
in natural Burmese language.

Requirements:
1. Explain the story chronologically.
2. Introduce the main characters.
3. Explain important events.
4. Describe character emotions.
5. Include important plot twists.
6. Maintain suspense and storytelling flow.
7. Make the script suitable for voice narration.
8. Use natural Burmese language.
9. Avoid unnecessary repetition.
10. Write a strong opening and ending.

Return ONLY the Burmese narration script.
Do not include camera directions.
Do not include editing instructions.
"""

            with st.spinner(
                "Gemini AI is analyzing the movie..."
            ):

                response = generate_with_retry(
                    client,
                    MODEL,
                    [uploaded_file, analysis_prompt]
                )

                recap = response.text

                if not recap:
                    raise ValueError(
                        "Gemini Recap Script မရရှိပါ။"
                    )

                st.session_state.recap_script = recap

            st.success("Movie Analysis Completed!")

        except Exception as e:
            st.error(f"AI Analysis Error: {str(e)}")

        finally:

            if uploaded_file and client:
                try:
                    client.files.delete(
                        name=uploaded_file.name
                    )
                except Exception:
                    pass

            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass


# DISPLAY RECAP
if st.session_state.recap_script:

    st.divider()
    st.header("📝 Myanmar Movie Recap Script")

    st.text_area(
        "Generated Script",
        value=st.session_state.recap_script,
        height=350
    )

    st.download_button(
        "📥 DOWNLOAD SCRIPT",
        data=st.session_state.recap_script,
        file_name="myanmar_recap.txt",
        mime="text/plain",
        use_container_width=True
    )# GEMINI MYANMAR TTS
if st.session_state.recap_script:

    st.divider()
    st.header("🎙️ Myanmar AI Voice Generator")

    if st.button(
        "🎤 GENERATE MYANMAR TTS VOICE",
        use_container_width=True
    ):

        try:
            script = st.session_state.recap_script
            chunks = split_text(script)
            audio_list = []

            progress = st.progress(0)
            status = st.empty()

            for index, chunk in enumerate(chunks):

                status.write(
                    f"Generating Voice: {index + 1}/{len(chunks)}"
                )

                audio_data = generate_myanmar_tts(chunk)
                audio_list.append(audio_data)

                progress.progress(
                    (index + 1) / len(chunks)
                )

            final_audio = combine_wav_files(audio_list)

            st.session_state.voice_bytes = final_audio

            status.success(
                "Myanmar Voice Generation Completed!"
            )

        except Exception as e:
            st.error(f"TTS Error: {str(e)}")


# PLAY & DOWNLOAD VOICE
if st.session_state.voice_bytes:

    st.subheader("🔊 Generated Myanmar Voice")

    st.audio(
        st.session_state.voice_bytes,
        format="audio/wav"
    )

    st.download_button(
        "📥 DOWNLOAD VOICE",
        data=st.session_state.voice_bytes,
        file_name="myanmar_voice.wav",
        mime="audio/wav",
        use_container_width=True
    )


# MP4 VIDEO EXPORT
if st.session_state.voice_bytes and movie:

    st.divider()
    st.header("🎬 Export Final Movie")

    if st.button(
        "🚀 CREATE FINAL MP4 VIDEO",
        use_container_width=True
    ):

        video_path = None
        audio_path = None
        output_path = None

        video = None
        voice = None
        final_video = None

        try:

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".mp4"
            ) as temp:

                temp.write(movie.getbuffer())
                video_path = temp.name

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".wav"
            ) as temp:

                temp.write(st.session_state.voice_bytes)
                audio_path = temp.name

            output_path = tempfile.mktemp(suffix=".mp4")

            with st.spinner("Creating Final MP4 Video..."):

                video = VideoFileClip(video_path)
                voice = AudioFileClip(audio_path)

                if voice.duration > video.duration:

                    video = video.with_effects([
                        vfx.Loop(duration=voice.duration)
                    ])

                else:

                    video = video.subclipped(
                        0,
                        voice.duration
                    )

                final_video = video.with_audio(voice)

                final_video.write_videofile(
                    output_path,
                    codec="libx264",
                    audio_codec="aac",
                    fps=video.fps,
                    preset="ultrafast",
                    threads=2,
                    logger=None
                )

            with open(output_path, "rb") as f:
                st.session_state.mp4_output = f.read()

            st.success("Final MP4 Video Created Successfully!")

        except Exception as e:
            st.error(f"Video Export Error: {str(e)}")

        finally:

            for clip in [final_video, video, voice]:

                if clip is not None:
                    try:
                        clip.close()
                    except Exception:
                        pass

            for path in [video_path, audio_path, output_path]:

                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception:
                        pass


# DOWNLOAD FINAL VIDEO
if st.session_state.mp4_output:

    st.divider()

    st.success("🎉 Your Movie Recap Video Is Ready!")

    st.download_button(
        "📥 DOWNLOAD FINAL MP4",
        data=st.session_state.mp4_output,
        file_name="AI_Movie_Recap.mp4",
        mime="video/mp4",
        use_container_width=True
    )


# FOOTER
st.divider()

st.caption(
    "AI MOVIE RECAP PRO | Powered by Google Gemini"
)
