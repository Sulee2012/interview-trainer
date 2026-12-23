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
    if st.button("🔄 Interview neu starten"):
        st.session_state.clear()
        st.rerun()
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
    if st.button("🔄 Interview neu starten"):
        st.session_state.clear()
        st.rerun()
