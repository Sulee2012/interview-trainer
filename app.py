import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Werkbank", page_icon="🧪")
st.title("🧪 Werkbank – API-Tests (Groq)")

groq = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=st.secrets["GROQ_API_KEY"],
)

tab_llm, tab_stt = st.tabs(["1️⃣ LLM-Test (Groq)", "2️⃣ STT-Test (Groq Whisper)"])

with tab_llm:
    if st.button("Frage generieren"):
        try:
            r = groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{
                    "role": "user",
                    "content": "Stelle mir EINE typische Frage aus einem Schweizer "
                               "Bewerbungsgespräch. Nur die Frage, keine Einleitung.",
                }],
                max_tokens=150,
            )
            st.success("✅ LLM funktioniert")
            st.markdown(f"> {r.choices[0].message.content}")
        except Exception as e:
            st.error(f"❌ {e}")
            st.info("Falls 'model not found': auf console.groq.com/models den exakten Modellnamen prüfen.")

with tab_stt:
    audio = st.audio_input("🎙️ Nimm ~20 Sek. auf: Sag deinen Namen + was du beruflich machst")
    if audio and st.button("Transkribieren"):
        try:
            tr = groq.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("aufnahme.wav", audio.getvalue()),
            )
            st.success("✅ Whisper funktioniert")
            st.markdown(f"**Ich habe verstanden:** _{tr.text}_")
        except Exception as e:
            st.error(f"❌ {e}")
