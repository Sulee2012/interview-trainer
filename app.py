import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Werkbank", page_icon="🧪")
st.title("🧪 Werkbank – Modell-Finder (Groq)")

groq = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=st.secrets["GROQ_API_KEY"],
)

tab_models, tab_stt = st.tabs(["1️⃣ Modell-Finder", "2️⃣ STT-Test"])

CHAT_PROMPT = [{"role": "user",
                "content": "Stelle mir EINE typische Frage aus einem Schweizer "
                           "Bewerbungsgespräch. Nur die Frage, keine Einleitung."}]

with tab_models:
    if st.button("📋 Modelle anzeigen"):
        with st.spinner("Lade Katalog..."):
            all_models = sorted(groq.models.list(), key=lambda m: m.created, reverse=True)
        audio = [m for m in all_models
                 if any(k in m.id.lower() for k in ("whisper", "tts", "playai", "guard", "embed"))]
        chat = [m for m in all_models if m.id not in [a.id for a in audio]]
        st.session_state["chat_models"] = [m.id for m in chat]

        st.markdown("**Chat-Modelle (neueste zuerst):**")
        for m in chat:
            st.code(m.id, language=None)
        st.markdown("**Audio-Modelle (Sprache):**")
        for m in audio:
            st.code(m.id, language=None)

    st.divider()
    guess = st.text_input("Modell-ID zum Testen:",
                          value=st.session_state.get("chat_models", [""])[0])
    if st.button("🧪 Mit diesem Modell eine Frage generieren"):
        try:
            r = groq.chat.completions.create(
                model=guess.strip(),
                messages=CHAT_PROMPT,
                max_tokens=150,
            )
            st.success(f"✅ `{guess.strip()}` funktioniert!")
            st.markdown(f"> {r.choices[0].message.content}")
            st.info("Diesen Modellnamen notieren – den bauen wir gleich fest ein.")
        except Exception as e:
            st.error(f"❌ {e}")

with tab_stt:
    audio_file = st.audio_input("🎙️ Nimm ~20 Sek. auf: Sag deinen Namen + was du beruflich machst")
    if audio_file and st.button("Transkribieren"):
        try:
            tr = groq.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("aufnahme.wav", audio_file.getvalue()),
            )
            st.success("✅ Whisper funktioniert")
            st.markdown(f"**Ich habe verstanden:** _{tr.text}_")
        except Exception as e:
            st.error(f"❌ {e}")
