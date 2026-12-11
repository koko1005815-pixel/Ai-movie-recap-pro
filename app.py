
import streamlit as st
from google import genai

st.set_page_config(
    page_title="AI Movie Recap Pro",
    page_icon="🎬"
)

st.title("🎬 AI MOVIE RECAP PRO")
st.subheader("မြန်မာ Movie Recap Studio")

st.write("Video တစ်ခုအတွက် မြန်မာ Recap ဇာတ်ညွှန်း ဖန်တီးပါ။")

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = None

movie = st.file_uploader(
    "Video ဖိုင်ထည့်ပါ",
    type=["mp4", "mov", "mkv"]
)

story = st.text_area(
    "ဇာတ်လမ်းအကြောင်း အကျဉ်းချုပ် (သိရှိပါက ထည့်ပါ)",
    placeholder="ဒီဇာတ်ကားအကြောင်း ရေးပါ..."
)

if st.button("GENERATE MYANMAR RECAP"):
    if not api_key:
        st.error("Gemini API Key မတွေ့ပါ။ Secrets ကိုစစ်ပါ။")
    elif not story.strip():
        st.warning("ဇာတ်လမ်းအကြောင်း အနည်းငယ် ရေးထည့်ပါ။")
    else:
        try:
            client = genai.Client(api_key=api_key)

            prompt = f"""
            အောက်ပါ ဇာတ်လမ်းအကြောင်းကို အခြေခံပြီး
            မြန်မာဘာသာဖြင့် သဘာဝကျပြီး စိတ်ဝင်စားဖွယ်
            Movie Recap ဇာတ်ညွှန်းတစ်ပုဒ် ရေးပေးပါ။
            မူရင်းဇာတ်ကား၏ စကားပြောခန်းများကို
            တိုက်ရိုက်ကူးယူခြင်းမပြုပါနှင့်။

            ဇာတ်လမ်းအကြောင်း:
            {story}
            """

            response = client.models.generate_content(
                model="gemini-3.5-flash lite",
                contents=prompt
            )

            st.subheader("မြန်မာ Movie Recap ဇာတ်ညွှန်း")
            st.write(response.text)

        except Exception as e:
            st.error(f"AI Error: {e}")
