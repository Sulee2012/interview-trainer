import streamlit as st
import requests
from openai import OpenAI

st.set_page_config(page_title="Werkbank", page_icon="🧪")
st.title("🧪 Werkbank – Endpunkt-Diagnose")

gh_token = st.secrets["GITHUB_TOKEN"]
stt = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=st.secrets["GROQ_API_KEY"],
)

tab_llm, tab_stt = st.tabs(["1️⃣ LLM-Endpunkt-Vergleich", "2️⃣ STT-Test (Groq Whisper)"])

PROMPT = {"role": "user", "content": "Nenne kurz 3 typische Bewerbungsfragen."}

with tab_llm:
    st.caption("Varianten A und B direkt vergleichen – inkl. Redirect-Kette.")

    if st.button("🅰️ Neuer Endpunkt (models.github.ai)"):
        try:
            resp = requests.post(
                "https://models.github.ai/inference/chat/completions",
                headers={
                    "Authorization": f"Bearer {gh_token}",
                    "Accept": "application/vnd.github+json",
                },
                json={"model": "openai/gpt-4o-mini", "messages": [PROMPT]},
                timeout=30,
            )
            st.write("Status:", resp.status_code)
            st.write("Finale URL:", resp.url)
            st.write("Redirect-Kette:",
                     [(r.status_code, r.headers.get("Location")) for r in resp.history])
            st.code(resp.text[:1200])
        except Exception as e:
            st.error(f"Verbindungsfehler: {e}")

    if st.button("🅱️ Alter Endpunkt (models.inference.ai.azure.com)"):
        try:
            resp = requests.post(
                "https://models.inference.ai.azure.com/chat/completions",
                headers={"Authorization": f"Bearer {gh_token}"},
                json={"model": "gpt-4o-mini", "messages": [PROMPT]},
                timeout=30,
            )
            st.write("Status:", resp.status_code)
            st.write("Finale URL:", resp.url)
            st.code(resp.text[:1200])
        except Exception as e:
            st.error(f"Verbindungsfehler: {e}")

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
            st.error(f"❌ {e}")
