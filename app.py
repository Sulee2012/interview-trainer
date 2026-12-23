import re
import html
from datetime import date
import streamlit as st
import requests
from openai import OpenAI

st.set_page_config(page_title="Bewerbungstrainer", page_icon="🎤")

# ================= Konfiguration =================
MODELL = "openai/gpt-oss-120b"
WHISPER = "whisper-large-v3-turbo"
MAX_NACHFRAGEN = 2

groq = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=st.secrets["GROQ_API_KEY"],
)

KATALOG = [
    {"frage": "Erzählen Sie kurz von sich und Ihrem beruflichen Werdegang.",
     "elemente": "aktuelle Rolle, 2-3 frühere Stationen, roter Faden zur ausgeschriebenen Stelle"},
    {"frage": "Was macht Sie für diese Stelle besonders geeignet?",
     "elemente": "2 konkrete Kompetenzen mit Bezug zur Stelle, mindestens 1 Beispiel"},
    {"frage": "Beschreiben Sie ein Projekt, das Sie zum Erfolg geführt haben. Was war Ihre Rolle?",
     "elemente": "Situation, Aufgabe, konkrete eigene Handlung, messbares Ergebnis (STAR)"},
    {"frage": "Wo sehen Sie Ihre grösste Schwäche – und was tun Sie dagegen?",
     "elemente": "echte, ehrliche Schwäche (keine Floskel), konkrete Gegenmassnahme"},
    {"frage": "Was war der Grund für Ihren letzten Jobwechsel?",
     "elemente": "nachvollziehbarer, positiv formulierter Grund, keine Kritik am alten Arbeitgeber"},
    {"frage": "Haben Sie noch Fragen an uns?",
     "elemente": "mindestens 1 konkrete, vorbereitete Frage zur Rolle, zum Team oder zur Unternehmenskultur"},
]

SYSTEM = """Du bist ein erfahrener, freundlicher HR-Verantwortlicher eines Schweizer Unternehmens
und führst ein Bewerbungsgespräch auf Hochdeutsch (Sie-Form).

Aufgabe: Bewerte die Antwort des Kandidaten auf die aktuelle Frage anhand der ERWARTETEN ELEMENTE.
- Wenn die Antwort konkret genug ist: Beginne mit "GUT:" und gib in 1-2 Sätzen ehrliches,
  inhaltliches Feedback (was gut war, was fehlt).
- Wenn die Antwort vage, ausweichend oder unvollständig ist: Beginne mit "NACHFRAGE:" und
  stelle GENAU EINE konkrete Nachfrage, die zu mehr Präzision führt.
- Maximal 2 Sätze. Keine Einleitungen, keine Meta-Kommentare.
- Falls eine Stellenanzeige mitgeliefert wird: beziehe Nachfragen und Feedback
  explizit auf die Anforderungen daraus."""

BEGRISSUNG = ("🗣️ **HR-Verantwortlicher:** «Guten Tag, schön, dass Sie da sind. "
              "Ich führe heute das Gespräch mit Ihnen – starten wir direkt mit der ersten Frage.»")

HILFE_BOX = (
    "**Wenn es gerade schwer ist** – Gespräche, Absagen, alles zusammen:\n\n"
    "- 📞 **Die Dargebotene Hand — Telefon 143**: kostenlos, anonym, Tag und Nacht — "
    "[dargebotenehand.ch](https://www.dargebotenehand.ch)\n"
    "- 📄 **UFS – Unabhängige Fachstelle für Sozialhilferecht**: Beratung bei "
    "Verfügungen und Kürzungen (via Suche «UFS Sozialhilferecht»)\n"
    "- 🏛️ **SKOS**: [skos.ch](https://skos.ch) — Regeln, Rechte, Übersicht der "
    "Beratungsstellen\n\n"
    "*Die App übt Gespräche. Sie ist keine Therapie und keine Rechtsberatung — "
    "die Stellen oben schon.*"
)

# ================= Hilfsfunktionen =================
def hole_inserat_url(url):
    """Holt eine URL und extrahiert grob den Text. Gibt Text oder None zurück."""
    try:
        resp = requests.get(url, timeout=12,
                            headers={"User-Agent": "Mozilla/5.0 (Bewerbungstrainer)"})
        if resp.status_code != 200:
            return None
        if url.lower().endswith(".pdf"):
            return None
        if "html" not in resp.headers.get("Content-Type", "").lower():
            return None
        text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", resp.text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
        text = re.sub(r"\s+", " ", text).strip()
        return text if len(text) >= 300 else None
    except Exception:
        return None

def inserat_kontext():
    quellen = [st.session_state.get("inserat_final"), st.session_state.get("inserat_url_geladen"), st.session_state.get("inserat")]
    ins = next((t for t in quellen if t), "")
    kopf = "\n\nDIE AUSGESCHRIEBENE STELLE (verknüpfe Nachfragen und Feedback explizit mit deren Anforderungen):"
    return (kopf + "\n" + ins) if ins else ""

def bewerte(frage, elemente, antwort, nachfragen_bisher):
    user = (f"AKTUELLE FRAGE: {frage}\n"
            f"ERWARTETE ELEMENTE: {elemente}\n"
            f"ANTWORT DES KANDIDATEN: {antwort}\n"
            f"(Nachfragen zu dieser Frage bisher: {nachfragen_bisher})")
    r = groq.chat.completions.create(
        model=MODELL,
        messages=[{"role": "system", "content": SYSTEM + inserat_kontext()},
                  {"role": "user", "content": user}],
        max_tokens=250, temperature=0.4,
    )
    return r.choices[0].message.content.replace("*", "").strip()

def abschlussbericht(verlauf):
    text = "\n\n".join(
        f"FRAGE: {v['frage']}\nANTWORT(EN): {' | '.join(v['antworten'])}\n"
        f"FEEDBACK: {' | '.join(v['feedbacks'])}" for v in verlauf)
    system = ("Du bist ein wohlwollender Karriere-Coach. Erstelle das Abschluss-Feedback "
              "eines simulierten Bewerbungsgesprächs. Struktur: 1) Gesamteindruck (2 Sätze) "
              "2) 'Das war gut:' 2-3 konkrete Stärken 3) 'Das üben wir als Nächstes:' GENAU 1 "
              "wichtigste Verbesserung mit konkretem Tipp 4) Ein ermutigender Schlusssatz. "
              "Hochdeutsch, Sie-Form, respektvoll.")
    r = groq.chat.completions.create(
        model=MODELL,
        messages=[{"role": "system", "content": system + inserat_kontext()},
                  {"role": "user", "content": text}],
        max_tokens=600, temperature=0.5,
    )
    return r.choices[0].message.content

def agency_nachweis():
    zeilen = [f"Bewerbungstrainer — Gesprächsnachweis ({date.today().isoformat()})"]
    for i, v in enumerate(st.session_state.verlauf, 1):
        zeilen.append(f"\n{i}. FRAGE: {v['frage']}")
        for a in v["antworten"]:
            zeilen.append(f"   ANTWORT: {a[:400]}")
    zeilen.append("\nErstellt von der Nutzerin / dem Nutzer selbst (freiwilliges Training).")
    return "\n".join(zeilen)

# ================= State =================
DEFAULTS = {"stufe": "start", "idx": 0, "nachfragen": 0, "phase": "frage",
            "transcript": "", "aktuelle_frage": None, "verlauf": [],
            "letzte_bewertung": "", "inserat": "",
            "inserat_final": "", "inserat_url_geladen": ""}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)

with st.sidebar:
    st.caption(f"Modell: {MODELL} · STT: {WHISPER} · Nachfragen: max {MAX_NACHFRAGEN}")
    if st.button("🔄 Interview neu starten", key="restart_sidebar"):
        st.session_state.clear()
        st.rerun()
        # ================= Start =================
if st.session_state.stufe == "start":
    st.title("🎤 Bewerbungstrainer")
    st.markdown(
        "Ein simuliertes Bewerbungsgespräch: **6 Fragen**, du antwortest **per Mikrofon**, "
        "sprichst frei wie im echten Gespräch. Der Interviewer bohrt nach, wenn Antworten "
        "vage sind. Am Ende gibt es einen Bericht – mit dem, was gut war, und einer Sache "
        "zum Üben.\n\n🔒 Nichts wird gespeichert, alles bleibt in dieser Session.")

    tab_text, tab_url = st.tabs(["📋 Text einfügen (empfohlen)", "🔗 URL laden (experimentell)"])

    with tab_text:
        st.text_area("Stellenanzeige (optional) – hier kannst du auch ein geladenes "
                     "Inserat korrigieren:", key="inserat", height=180)

    with tab_url:
        url = st.text_input("URL des Inserats:", key="inserat_url")
        if st.button("🔗 Inserat von URL laden", key="load_url"):
            if not url.strip().startswith("http"):
                st.warning("Bitte eine vollständige URL einfügen (https://...)")
            else:
                with st.spinner("Lade Inserat..."):
                    geholt = hole_inserat_url(url.strip())
                if geholt:
                    st.session_state["inserat_url_geladen"] = geholt
                    st.success(f"✅ Inserat geladen ({len(geholt)} Zeichen) – "
                               "die Vorschau unten berücksichtigt es.")
                else:
                    st.error("❌ URL nicht erreichbar oder kein Inserat-Text gefunden. "
                             "Bitte im Tab «Text einfügen» manuell einfügen.")

    fertig = (st.session_state.get("inserat", "").strip()
              or st.session_state.get("inserat_url_geladen", ""))
    if fertig:
        with st.expander("👁️ Vorschau – so sieht die KI dein Inserat"):
            st.write(fertig[:1500] + ("..." if len(fertig) > 1500 else ""))

    if st.button("Interview starten", type="primary", key="start_interview"):
        st.session_state["inserat_final"] = fertig
        st.session_state.stufe = "interview"
        st.rerun()

    with st.expander("🆘 Hilfe jenseits der App"):
        st.markdown(HILFE_BOX)

# ================= Interview =================
elif st.session_state.stufe == "interview":
    idx = st.session_state.idx
    frage = st.session_state.aktuelle_frage or KATALOG[idx]["frage"]
    if idx == 0 and st.session_state.nachfragen == 0 and not st.session_state.verlauf:
        st.info(BEGRISSUNG)
    elemente = KATALOG[idx]["elemente"]
    st.caption(f"Frage {idx+1} von {len(KATALOG)}")
    st.markdown(f"### {frage}")

    if st.session_state.phase == "frage":
        audio = st.audio_input(
            "🎙️ Antwort aufnehmen – sprich frei, 1–2 Minuten sind ok",
            key=f"a{idx}-{st.session_state.nachfragen}")
        if audio and st.button("Antwort abschicken", key="submit_answer"):
            try:
                with st.spinner("Transkribiere deine Antwort..."):
                    tr = groq.audio.transcriptions.create(
                        model=WHISPER, file=("antwort.wav", audio.getvalue()))
            except Exception as e:
                msg = str(e)
                if "429" in msg or "rate" in msg.lower():
                    st.warning("⏳ Das Free-Tier braucht eine Kurz-Pause. "
                               "Warte ~60 Sekunden und klicke erneut.")
                else:
                    st.error(f"STT-Fehler: {e}")
                st.stop()
            st.session_state.transcript = tr.text
            st.session_state.phase = "check"
            st.rerun()

    elif st.session_state.phase == "check":
        korrektur = st.text_area(
            "Ich habe verstanden. Korrigiere, falls etwas falsch erkannt wurde:",
            st.session_state.transcript, height=130)
        c1, c2 = st.columns(2)
        if c1.button("✅ So war es – Feedback bitte", type="primary", key="confirm_answer"):
            try:
                with st.spinner("Der Interviewer denkt..."):
                    reply = bewerte(frage, elemente, korrektur,
                                    st.session_state.nachfragen)
            except Exception as e:
                msg = str(e)
                if "429" in msg or "rate" in msg.lower():
                    st.warning("⏳ Free-Tier-Pause: ~60 Sekunden warten, dann erneut klicken.")
                else:
                    st.error(f"API-Fehler: {e}")
                st.stop()
            if len(st.session_state.verlauf) == idx:
                st.session_state.verlauf.append(
                    {"frage": frage, "antworten": [], "feedbacks": []})
            st.session_state.verlauf[-1]["antworten"].append(korrektur)
            if reply.startswith("NACHFRAGE:") and st.session_state.nachfragen < MAX_NACHFRAGEN:
                st.session_state.nachfragen += 1
                st.session_state.aktuelle_frage = reply.replace(
                    "NACHFRAGE:", "").strip()
                st.session_state.transcript = ""
                st.session_state.phase = "frage"
                st.toast("Der Interviewer bohrt nach... 🎯")
                st.rerun()
            elif reply.startswith("NACHFRAGE:"):
                offen = reply.replace("NACHFRAGE:", "").strip()
                st.session_state.letzte_bewertung = (
                    "📌 Offene Frage des Interviewers (fürs nächste Üben): " + offen)
                st.session_state.verlauf[-1]["feedbacks"].append(
                    st.session_state.letzte_bewertung)
                st.session_state.phase = "feedback"
                st.rerun()
            else:
                st.session_state.letzte_bewertung = reply.replace(
                    "GUT:", "").replace("NACHFRAGE:", "").strip()
                st.session_state.verlauf[-1]["feedbacks"].append(
                    st.session_state.letzte_bewertung)
                st.session_state.phase = "feedback"
                st.rerun()
        if c2.button("↩️ Neu aufnehmen", key="retake"):
            st.session_state.phase = "frage"
            st.rerun()

    elif st.session_state.phase == "feedback":
        if st.session_state.letzte_bewertung.startswith("📌"):
            st.info(st.session_state.letzte_bewertung)
        else:
            st.success(st.session_state.letzte_bewertung)
        if st.button("Weiter", type="primary", key="next_question"):
            st.session_state.idx += 1
            st.session_state.nachfragen = 0
            st.session_state.aktuelle_frage = None
            st.session_state.transcript = ""
            if st.session_state.idx >= len(KATALOG):
                st.session_state.stufe = "bericht"
            st.session_state.phase = "frage"
            st.rerun()

# ================= Bericht =================
elif st.session_state.stufe == "bericht":
    st.balloons()
    st.header("🎓 Dein Abschluss-Feedback")
    with st.spinner("Coach erstellt Bericht..."):
        try:
            st.markdown(abschlussbericht(st.session_state.verlauf))
        except Exception as e:
            msg = str(e)
            if "429" in msg or "rate" in msg.lower():
                st.warning("⏳ Free-Tier-Pause: ~60 Sekunden warten, dann diese Seite neu laden.")
            else:
                st.error(f"API-Fehler: {e}")
    st.divider()
    st.download_button(
        "📄 Gesprächsnachweis herunterladen (deine Entscheidung, wohin)",
        agency_nachweis(), file_name="gespraechsnachweis.txt", mime="text/plain",
        key="download_nachweis")
    st.caption("Die App meldet nichts automatisch — du entscheidest, wohin der Nachweis geht.")
    with st.expander("🆘 Hilfe jenseits der App"):
        st.markdown(HILFE_BOX)
    st.divider()
    if st.button("🔄 Neu starten", key="restart_bericht"):
        st.session_state.clear()
        st.rerun()
