import streamlit as st
import tempfile
import time
import os
from google import genai

# =================================
# PAGE CONFIG
# =================================

st.set_page_config(
    page_title="AI Movie Recap Pro",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 AI MOVIE RECAP PRO")
st.subheader("Automatic Myanmar Movie Recap")

st.write(
    "Upload Movie → AI Analysis → Myanmar Recap"
)

# =================================
# API KEY
# =================================

try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = None

MODEL = "gemini-3.8-flash"

# =================================
# GEMINI RETRY FUNCTION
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

                    raise Exception(
                        "Gemini Server အလုပ်များနေပါတယ်။ "
                        "ခဏစောင့်ပြီး ပြန်စမ်းပါ။"
                    )

                wait_time = 5 * (attempt + 1)

                time.sleep(wait_time)

            else:

                raise

# =================================
# SETTINGS
# =================================

st.sidebar.title("⚙️ Settings")

recap_length = st.sidebar.selectbox(
    "Recap Video Length",
    ["10 Minutes"]
)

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
# MOVIE UPLOAD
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

    if size_mb > 200:

        st.error(
            "Maximum upload size is 200 MB."
        )

        movie = None

# =================================
# GENERATE RECAP
# =================================

if st.button(
    "🚀 ANALYZE MOVIE & GENERATE RECAP",
    use_container_width=True
):

    if not API_KEY:

        st.error(
            "Gemini API Key မတွေ့ပါ။ Secrets ကိုစစ်ပါ။"
        )

    elif not movie:

        st.warning(
            "Movie Video Upload လုပ်ပါ။"
        )

    else:

        client = genai.Client(
            api_key=API_KEY
        )

        temp_path = None
        uploaded_file = None

        try:

            # SAVE VIDEO

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=os.path.splitext(movie.name)[1]
            ) as temp:

                temp.write(movie.getbuffer())

                temp_path = temp.name

            # UPLOAD VIDEO

            with st.status(
                "Uploading Movie to AI...",
                expanded=True
            ) as status:

                uploaded_file = client.files.upload(
                    file=temp_path
                )

                st.write("Movie uploaded successfully.")

                st.write(
                    "Waiting for video processing..."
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
                            "Gemini video processing failed."
                        )

                    if time.time() - start_time > 900:

                        raise Exception(
                            "Video processing timeout."
                        )

                    time.sleep(5)

                status.update(
                    label="Movie processing completed!",
                    state="complete"
                )

            # MOVIE ANALYSIS

            st.info(
                "AI is analyzing the movie..."
            )

            analysis_prompt = """
You are a professional movie analyst.

Analyze the uploaded movie carefully.

Write a detailed chronological summary in Burmese.

Include:

1. Main characters
2. Important events
3. Story development
4. Major turning points
5. Ending
6. Important scene timestamps when possible

Do not invent events that are not visible
or supported by the movie.

Do not reproduce original movie dialogue.

Write an original summary.
"""

            analysis = generate_with_retry(
                client,
                MODEL,
                [
                    uploaded_file,
                    analysis_prompt
                ]
            )

            if not analysis.text:

                raise Exception(
                    "Movie analysis returned no text."
                )

            st.success(
                "Movie Analysis Completed!"
            )

            with st.expander(
                "View Movie Analysis"
            ):

                st.write(analysis.text)

            # GENERATE RECAP

            recap_prompt = f"""
You are a professional Myanmar movie recap writer.

Create an original Burmese narration script
based ONLY on the following movie analysis.

Target narration duration: {recap_length}.

Style: {recap_style}

Requirements:

1. Start with a powerful opening hook.
2. Explain the story chronologically.
3. Introduce important characters naturally.
4. Maintain audience interest.
5. Use natural spoken Burmese.
6. Include smooth scene transitions.
7. Explain the ending accurately.
8. Do not copy original movie dialogue.
9. Do not invent unsupported story events.
10. Make the script suitable for voiceover recording.

MOVIE ANALYSIS:

{analysis.text}
"""

            st.info(
                "Generating Myanmar Recap Script..."
            )

            recap = generate_with_retry(
                client,
                MODEL,
                recap_prompt
            )

            if not recap.text:

                raise Exception(
                    "Recap generation returned no text."
                )

            # SHOW RESULT

            st.success(
                "Myanmar Recap Generated!"
                )
