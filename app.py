import streamlit as st
import requests
from openai import OpenAI

st.set_page_config(page_title="Werkbank", page_icon="🧪")
st.title("🧪 Werkbank – API-Tests")

# --- Clients (Keys kommen aus den Cloud-Secrets, nie aus dem Code) ---
llm = OpenAI(
    base_url="https://models.github.ai/inference",
    api_key=st.secrets["GITHUB_TOKEN"],
)
stt = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=st.secrets["GROQ_API_KEY"],
)

tab_llm, tab_stt = st.tabs(["1️⃣ LLM-Diagnose", "2️⃣ STT-Test (Groq Whisper)"])

# ---------- Tab 1: Roh-Diagnose ----------
with tab_llm:
    st.caption("Testet die Model-API direkt und zeigt die rohe Antwort.")
    if st.button("🔍 Rohtest"):
        try:
            resp = requests.post(
                "https://models.github.ai/inference/chat/completions",
                headers={"Authorization": f"Bearer {st.secrets['GITHUB_TOKEN']}"},
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": [{"role": "user",
                                  "content": "Nenne kurz 3 typische Bewerbungsfragen."}],
                },
                timeout=30,
            )
            st.write("HTTP-Status:", resp.status_code)
            st.code(resp.text[:1000])
        except Exception as e:
            st.error(f"Verbindungsfehler: {e}")

# ---------- Tab 2: Spracherkennung ----------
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
        except Exception as e:
            st.error(f"❌ Fehlgeschlagen: {e}")
