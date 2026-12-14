import io
import wave
import streamlit as st
import tempfile
import time
import os

from google import genai
from gtts import gTTS
from moviepy import VideoFileClip, AudioFileClip, vfx
def generate_myanmar_tts(text):
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )

    response = client.models.generate_content(
        model="gemini-3.8-flash-tts",
        contents=[{
            "role": "user",
            "parts": [{
                "text": text,
                "speech_metadata": {
                    "style": (
                        "Deep, calm, mature male narrator. "
                        "Cinematic storytelling, clear Burmese "
                        "pronunciation, steady pace."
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

    audio_data = (
        response.candidates[0]
        .content.parts[0]
        .inline_data.data
    )

    return audio_data

st.set_page_config(
    page_title="AI Movie Recap Pro",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 AI MOVIE RECAP PRO")
st.subheader("Automatic Myanmar Movie Recap")

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = None

MODEL = "gemini-3.8-flash"

if "recap_script" not in st.session_state:
    st.session_state["recap_script"] = None

if "mp4_output" not in st.session_state:
    st.session_state["mp4_output"] = None# GEMINI RETRY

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
                "503",
                "UNAVAILABLE",
                "429",
                "RESOURCE_EXHAUSTED",
                "500",
                "INTERNAL"
            ])

            if not temporary or attempt == 3:
                raise

            time.sleep(5 * (2 ** attempt))


# SETTINGS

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

    st.write(f"File Size: {size_mb:.1f} MB")# GENERATE RECAP

if st.button(
    "🚀 ANALYZE MOVIE & GENERATE RECAP",
    use_container_width=True
):

    st.session_state["recap_script"] = None
    st.session_state["mp4_output"] = None

    if not API_KEY:
        st.error("Gemini API Key မတွေ့ပါ။")

    elif not movie:
        st.warning("Movie Video Upload လုပ်ပါ။")

    elif movie.size > 200 * 1024 * 1024:
        st.error("Maximum upload size is 200 MB.")

    else:

        client = None
        temp_path = None
        uploaded_file = None

        try:

            client = genai.Client(api_key=API_KEY)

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

            analysis_prompt = """
Analyze this movie carefully.

Write a detailed chronological summary
in natural Burmese.

Include:
1. Main characters
2. Important events
3. Story development
4. Major turning points
5. Ending

Do not invent events.
Do not copy original dialogue.
"""

            st.info("Analyzing Movie...")

            analysis = generate_with_retry(
                client,
                MODEL,
                [uploaded_file, analysis_prompt]
            )

            if not analysis.text:
                raise Exception("Analysis returned no text.")

            st.success("Movie Analysis Completed!")

            with st.expander("View Movie Analysis"):
                st.write(analysis.text)

            recap_prompt = f"""
Create an original Myanmar movie recap narration.

Target duration: 10 minutes.

Style: {recap_style}

Requirements:
1. Powerful opening hook.
2. Chronological storytelling.
3. Natural spoken Burmese.
4. Interesting transitions.
5. Accurate ending.
6. No copied movie dialogue.
7. Do not invent unsupported events.

Write a complete narration script.

MOVIE ANALYSIS:

{analysis.text}
"""

            st.info("Generating Myanmar Recap...")

            recap = generate_with_retry(
                client,
                MODEL,
                recap_prompt
            )

            if not recap.text:
                raise Exception("Recap returned no text.")

            st.session_state["recap_script"] = recap.text

            st.success("Recap Generated!")

        except Exception as e:

            st.error(f"AI Error: {str(e)}")

        finally:

            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

            if client is not None and uploaded_file is not None:

                try:
                    client.files.delete(
                        name=uploaded_file.name
                    )
                except Exception:
                    pass


# RECAP SCRIPT DISPLAY

if st.session_state["recap_script"]:

    st.header("📝 Myanmar Movie Recap")

    st.write(st.session_state["recap_script"])

    st.download_button(
        "📥 Download Recap Script",
        data=st.session_state["recap_script"],
        file_name="Myanmar_Movie_Recap.txt",
        mime="text/plain"
)# CREATE MP4 VIDEO

st.divider()

st.header("🎥 CREATE MP4 VIDEO")

if st.button(
    "🎬 GENERATE MP4 VIDEO",
    use_container_width=True
):

    if not movie:
        st.error("Movie Video ပြန် Upload လုပ်ပါ။")

    elif not st.session_state["recap_script"]:
        st.warning("အရင်ဆုံး Recap Script ထုတ်ပါ။")

    else:

        input_path = None
        audio_path = None
        output_path = None

        source = None
        voice = None
        video = None
        final_video = None

        try:

            with st.spinner(
                "Creating Myanmar Voice Over..."
            ):

                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=".mp4"
                ) as f:

                    f.write(movie.getbuffer())
                    input_path = f.name

                audio_path = tempfile.mktemp(
                    suffix=".mp3"
                )

                output_path = tempfile.mktemp(
                    suffix=".mp4"
                )

                tts = gTTS(
                    text=st.session_state["recap_script"],
                    lang="my",
                    slow=False
                )

                tts.save(audio_path)

            st.success("Myanmar Voice Over Created!")

            with st.spinner(
                "Combining Video and Voice Over..."
            ):

                source = VideoFileClip(input_path)
                voice = AudioFileClip(audio_path)

                if source.duration >= voice.duration:

                    video = (
                        source
                        .without_audio()
                        .subclipped(0, voice.duration)
                    )

                else:

                    video = (
                        source
                        .without_audio()
                        .with_effects([
                            vfx.Loop(duration=voice.duration)
                        ])
                    )

                final_video = (
                    video
                    .with_audio(voice)
                    .with_duration(voice.duration)
                )

                final_video.write_videofile(
                    output_path,
                    codec="libx264",
                    audio_codec="aac",
                    preset="ultrafast",
                    bitrate="2500k",
                    fps=24,
                    threads=2,
                    logger=None
                )

            with open(output_path, "rb") as f:
                st.session_state["mp4_output"] = f.read()

            st.success("🎉 MP4 VIDEO CREATED!")

        except Exception as e:

            st.error(f"Video Export Error: {str(e)}")

        finally:

            for clip in [
                final_video,
                video,
                voice,
                source
            ]:

                if clip is not None:

                    try:
                        clip.close()
                    except Exception:
                        pass

            
    for path in [
            input_path,
            audio_path,
            output_path
        ]:

            if path and os.path.exists(path):

                try:
                    os.remove(path)
                except Exception:
                    pass


# =================================
# GEMINI MYANMAR TTS
# =================================

if st.session_state.get("recap_script"):

    st.divider()
    st.header("🎙️ Myanmar AI Voice Generator")

    if st.button(
        "🎤 GENERATE MYANMAR TTS VOICE",
        use_container_width=True
    ):

        # TTS generation code goes here
        pass

        try:
            with st.spinner("Gemini အသံထုတ်နေပါတယ်..."):

                audio_data = generate_myanmar_tts(
                    st.session_state["recap_script"]
                )

                audio_buffer = io.BytesIO()

                with wave.open(audio_buffer, "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(24000)
                    wav.writeframes(audio_data)

                st.session_state["tts_output"] = (
                    audio_buffer.getvalue()
                )

            st.success("အသံထုတ်ခြင်း အောင်မြင်ပါပြီ!")

        except Exception as e:
            st.error(f"TTS Error: {str(e)}")

    if st.session_state.get("tts_output"):

        st.audio(
            st.session_state["tts_output"],
            format="audio/wav"
        )

        st.download_button(
            "📥 DOWNLOAD MYANMAR VOICE",
            data=st.session_state["tts_output"],
            file_name="Myanmar_Narration.wav",
            mime="audio/wav",
            use_container_width=True
        )
                        pass# DOWNLOAD MP4

if st.session_state["mp4_output"]:

    st.video(st.session_state["mp4_output"])

    st.download_button(
        "📥 DOWNLOAD FINAL MP4 VIDEO",
        data=st.session_state["mp4_output"],
        file_name="Myanmar_Movie_Recap.mp4",
        mime="video/mp4",
        use_container_width=True
    )


# FOOTER

st.divider()

st.caption("AI MOVIE RECAP PRO | Version 3.0")

