import streamlit as st
import tempfile
import time
import os
from google import genai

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


# =================================
# GEMINI RETRY
# =================================

def generate_with_retry(client, model, contents):

    for attempt in range(3):

        try:
            return client.models.generate_content(
                model=model,
                contents=contents
            )

        except Exception as e:

            error = str(e).upper()

            if (
                "503" in error
                or "UNAVAILABLE" in error
                or "429" in error
                or "RESOURCE_EXHAUSTED" in error
            ):

                if attempt == 2:
                    raise

                time.sleep(5 * (attempt + 1))

            else:
                raise


# =================================
# SETTINGS
# =================================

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

st.sidebar.info(
    "Maximum Movie Duration: 30 Minutes"
)


# =================================
# VIDEO UPLOAD
# =================================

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


# =================================
# GENERATE RECAP
# =================================

if st.button(
    "🚀 ANALYZE MOVIE & GENERATE RECAP",
    use_container_width=True
):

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

            client = genai.Client(
                api_key=API_KEY
            )

            # SAVE VIDEO

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=os.path.splitext(movie.name)[1]
            ) as temp:

                temp.write(movie.getbuffer())
                temp_path = temp.name

            # UPLOAD AND PROCESS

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

            # MOVIE ANALYSIS

            analysis_prompt = """
Analyze this movie carefully.

Write a detailed chronological summary in Burmese.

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

            # RECAP SCRIPT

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

            st.success("Recap Generated!")

            st.header("📝 Myanmar Movie Recap")

            st.write(recap.text)

            st.download_button(
                "📥 Download Recap Script",
                data=recap.text,
                file_name="Myanmar_Movie_Recap.txt",
                mime="text/plain"
            )

            st.session_state["recap_script"] = recap.text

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


# =================================
# FOOTER
# =================================

st.divider()

st.caption(
    "AI MOVIE RECAP PRO | Version 2.2"
                        )
