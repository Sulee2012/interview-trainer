import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Werkbank", page_icon="🧪")
st.title("🧪 Werkbank – API-Tests")

# --- Clients ---
llm = OpenAI(
    base_url="https://models.github.ai/inference",   # neuer Endpunkt
    api_key=st.secrets["GITHUB_TOKEN"],
)
stt = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=st.secrets["GROQ_API_KEY"],
)

tab_llm, tab_stt = st.tabs(["1️⃣ LLM-Test (GitHub Models)", "2️⃣ STT-Test (Groq Whisper)"])

# ---------- Tab 1: Kann das LLM Fragen stellen? ----------
git add app.py
git commit -m "diagnose llm"
git push

# ---------- Tab 2: Versteht Whisper mich? ----------
with tab_stt:
    audio = st.audio_input("🎙️ Nimm ~20 Sek. auf: Sag deinen Namen + was du beruflich machst")
    if audio and st.button("Transkribieren"):
        try:
            tr = stt.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("aufnahme.wav", audio.getvalue()),
            )
            st.success("✅ Groq Whisper funktioniert")
            st.markdown(f"**Ich habe verstanden:** _{tr.text}_")
            st.caption(f"Konfidenz-Logprob: {getattr(tr, 'avg_logprob', 'n/a')}")
        except Exception as e:
            st.error(f"❌ Fehlgeschlagen: {e}")