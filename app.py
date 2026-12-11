import streamlit as st

st.set_page_config(
    page_title="AI Movie Recap Pro",
    page_icon="🎬"
)

st.title("🎬 AI MOVIE RECAP PRO")
st.subheader("မြန်မာ Movie Recap Studio")

st.write("Welcome to AI Movie Recap Pro")

movie = st.file_uploader(
    "ရုပ်ရှင် Video ဖိုင်ထည့်ပါ",
    type=["mp4", "mov", "mkv"]
)

if movie:
    st.success("Video တင်ပြီးပါပြီ။")
    st.video(movie)

if st.button("START AUTO RECAP"):
    st.info("AI Recap စနစ်ကို မကြာမီ ချိတ်ဆက်ပါမယ်။")
