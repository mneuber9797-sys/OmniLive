import hmac
import json
import os
import re
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from google import genai
from google.genai import types

# ---------------------------------------------------------------------------
# PAGE CONFIG & ANTHRACITE THEME STYLING
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="OmniLive",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="collapsed",
)

TZ = ZoneInfo("Europe/Berlin")
DATA_FILE = "omnilive_history.json"

LIFE_AREAS = [
    {"key": "Gesundheit", "color": "#22C55E", "label": "Gesundheit"},
    {"key": "Finanzen", "color": "#3B82F6", "label": "Finanzen"},
    {"key": "Freunde", "color": "#EAB308", "label": "Freunde"},
    {"key": "Hobbys", "color": "#F97316", "label": "Hobbys"},
    {"key": "Beziehung", "color": "#EF4444", "label": "Beziehung"},
    {"key": "Freude", "color": "#A855F7", "label": "Freude"},
]

CUSTOM_CSS = """
<style>
    :root {
        --bg-main: #16181C;
        --bg-card: #1E2025;
        --bg-elevated: #262930;
        --border-subtle: #2E323B;
        --text-primary: #F3F4F6;
        --text-muted: #9CA3AF;
        --accent-slate: #64748B;
    }

    .stApp {
        background-color: #16181C;
        color: #F3F4F6;
    }

    #MainMenu, footer, header {visibility: hidden;}
    .block-container {
        padding-top: 1.6rem;
        padding-bottom: 3rem;
        max-width: 1180px;
    }

    .omnilive-brand {
        font-size: 1.65rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: #F3F4F6;
        display: flex;
        align-items: center;
        gap: 0.55rem;
        padding-top: 0.15rem;
    }
    .omnilive-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: linear-gradient(135deg, #22C55E, #3B82F6, #A855F7);
        display: inline-block;
    }

    div[data-testid="stRadio"] > div {
        flex-direction: row;
        gap: 0.5rem;
        background-color: #1E2025;
        padding: 0.3rem;
        border-radius: 10px;
        border: 1px solid #2E323B;
        width: fit-content;
    }
    div[data-testid="stRadio"] > div > label {
        background-color: transparent;
        padding: 0.38rem 1.05rem;
        border-radius: 7px;
        border: none;
        color: #9CA3AF !important;
        font-weight: 500;
        font-size: 0.92rem;
        transition: all 0.18s ease;
        margin-right: 0 !important;
    }
    div[data-testid="stRadio"] > div > label:hover {
        color: #F3F4F6 !important;
        background-color: #262930;
    }
    div[data-testid="stRadio"] > div > label[data-checked="true"],
    div[data-testid="stRadio"] > div > label:has(input:checked) {
        background-color: #2A2E37 !important;
        color: #F3F4F6 !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.35);
    }
    div[data-testid="stRadio"] > div > label > div:first-child {
        display: none;
    }

    .slot-card {
        background-color: #262930;
        border: 1px solid #323742;
        border-radius: 9px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.6rem;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.92rem;
        color: #F3F4F6;
    }

    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background-color: #1E2025 !important;
        color: #F3F4F6 !important;
        border: 1px solid #2E323B !important;
        border-radius: 10px !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #64748B !important;
        box-shadow: none !important;
    }

    .stButton > button {
        background-color: #262930;
        color: #F3F4F6;
        border: 1px solid #353A45;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.15s ease;
    }
    .stButton > button:hover {
        background-color: #323743;
        border-color: #4B5262;
        color: #FFFFFF;
    }

    .area-row {
        background-color: #1E2025;
        border: 1px solid #2E323B;
        border-radius: 10px;
        padding: 0.85rem 1.1rem;
        margin-bottom: 0.55rem;
        display: grid;
        grid-template-columns: 165px 1.1fr 1.1fr 1.2fr;
        gap: 1rem;
        align-items: center;
    }
    .area-cell-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9CA3AF;
        margin-bottom: 0.2rem;
    }
    .area-cell-value {
        font-size: 0.92rem;
        color: #F3F4F6;
        line-height: 1.35;
    }
    @media (max-width: 850px) {
        .area-row {
            grid-template-columns: 1fr;
            gap: 0.5rem;
        }
    }

    hr {
        border-color: #2A2E37 !important;
        margin: 1.1rem 0 !important;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# PASSWORD PROTECTION GATE
# ---------------------------------------------------------------------------
def require_authentication():
    if st.session_state.get("authenticated", False):
        return

    st.markdown("<div style='height: 12vh;'></div>", unsafe_allow_html=True)
    _, login_col, _ = st.columns([1.3, 1.4, 1.3])
    with login_col:
        with st.container(border=True):
            st.markdown(
                '<div class="omnilive-brand" style="justify-content:center; margin-bottom:0.4rem;">'
                '<span class="omnilive-dot"></span>OmniLive</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                "<p style='text-align:center; color:#9CA3AF; font-size:0.88rem; margin-bottom:1.1rem;'>"
                "Geschützter Bereich – bitte Passwort eingeben</p>",
                unsafe_allow_html=True,
            )
            with st.form("omnilive_login_form"):
                pw_input = st.text_input(
                    "Passwort",
                    type="password",
                    placeholder="Passwort eingeben",
                    label_visibility="collapsed",
                )
                login_btn = st.form_submit_button("Entsperren", use_container_width=True)

            if login_btn:
                expected_pw = str(st.secrets.get("APP_PASSWORD", "OmniLex"))
                if hmac.compare_digest(pw_input, expected_pw):
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Falsches Passwort.")

    st.stop()


require_authentication()


# ---------------------------------------------------------------------------
# GOOGLE CALENDAR APPS SCRIPT BRIDGE & GEMINI CLIENT
# ---------------------------------------------------------------------------
def call_calendar_script(payload: dict) -> dict:
    script_url = str(st.secrets.get("CALENDAR_SCRIPT_URL", "")).strip()
    if not script_url or "HIER_DEINE" in script_url:
        return {"error": "Bitte hinterlege `CALENDAR_SCRIPT_URL` in `st.secrets`."}
    payload["secret"] = str(st.secrets.get("APP_PASSWORD", "OmniLex"))
    try:
        resp = requests.post(script_url, json=payload, timeout=12)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        return {"error": f"Kalender-Verbindungsfehler: {exc}"}


def get_gemini_client():
    api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def fetch_events(time_min: datetime, time_max: datetime) -> tuple[list[dict], str | None]:
    res = call_calendar_script(
        {
            "action": "list",
            "timeMin": time_min.isoformat(),
            "timeMax": time_max.isoformat(),
        }
    )
    if "error" in res:
        return [], res["error"]

    parsed = []
    for item in res.get("events", []):
        try:
            s_dt = datetime.fromisoformat(item["start"]).astimezone(TZ)
            e_dt = datetime.fromisoformat(item["end"]).astimezone(TZ)
            parsed.append(
                {
                    "id": item.get("id"),
                    "summary": item.get("summary", "(Ohne Titel)"),
                    "start": s_dt,
                    "end": e_dt,
                }
            )
        except Exception:
            continue
    return sorted(parsed, key=lambda x: x["start"]), None


def create_calendar_event(title: str, start_dt: datetime, end_dt: datetime) -> dict:
    return call_calendar_script(
        {
            "action": "create",
            "title": title or "Termin",
            "start": start_dt.isoformat(),
            "end": end_dt.isoformat(),
        }
    )


def update_calendar_event(event_id: str, new_title: str | None, new_start: datetime | None, new_end: datetime | None) -> dict:
    payload = {"action": "update", "eventId": event_id}
    if new_title:
        payload["title"] = new_title
    if new_start and new_end:
        payload["start"] = new_start.isoformat()
        payload["end"] = new_end.isoformat()
    return call_calendar_script(payload)


def delete_calendar_event(event_id: str) -> dict:
    return call_calendar_script({"action": "delete", "eventId": event_id})


# ---------------------------------------------------------------------------
# SLOT CALCULATION & FORMATTING ENGINE (Wann? & Dann?)
# ---------------------------------------------------------------------------
def fmt_hhmm(dt: datetime) -> str:
    return dt.strftime("%H.%MUhr")


def build_slot_proposal(slot_start: datetime, slot_end: datetime, all_events: list[dict], title: str) -> dict:
    day_events = [
        ev for ev in all_events
        if ev["start"].date() == slot_start.date() or ev["end"].date() == slot_start.date()
    ]
    prev_events = [ev for ev in day_events if ev["end"] <= slot_start]
    next_events = [ev for ev in day_events if ev["start"] >= slot_end]

    if prev_events:
        last_ev = max(prev_events, key=lambda x: x["end"])
        vorher_str = f"{last_ev['summary']} bis {fmt_hhmm(last_ev['end'])}"
    else:
        vorher_str = "Kein Termin"

    if next_events:
        first_ev = min(next_events, key=lambda x: x["start"])
        danach_str = f"{first_ev['summary']} ab {fmt_hhmm(first_ev['start'])}"
    else:
        danach_str = "Kein Termin"

    formatted = (
        f"{slot_start.strftime('%d.%m')} / "
        f"{fmt_hhmm(slot_start)} - {fmt_hhmm(slot_end)} / "
        f"Vorher: {vorher_str} / "
        f"Danach: {danach_str}"
    )
    return {
        "title": title or "Neuer Termin",
        "start": slot_start,
        "end": slot_end,
        "formatted": formatted,
    }


def find_next_free_slots(
    all_events: list[dict],
    search_start: datetime,
    search_end: datetime,
    duration_minutes: int,
    title: str,
    count: int = 3,
    day_start_hour: int = 8,
    day_end_hour: int = 20,
) -> list[dict]:
    proposals = []
    duration = timedelta(minutes=max(15, duration_minutes))
    current_day = search_start.date()
    last_day = search_end.date()

    while current_day <= last_day and len(proposals) < count:
        win_start = datetime.combine(current_day, time(day_start_hour, 0), tzinfo=TZ)
        win_end = datetime.combine(current_day, time(day_end_hour, 0), tzinfo=TZ)
        if win_start < search_start:
            minute_mod = search_start.minute % 5
            rounded = search_start if minute_mod == 0 else search_start + timedelta(minutes=(5 - minute_mod))
            win_start = max(win_start, rounded.replace(second=0, microsecond=0))

        if win_start + duration <= win_end:
            day_busy = sorted(
                [
                    (max(ev["start"], win_start), min(ev["end"], win_end))
                    for ev in all_events
                    if ev["end"] > win_start and ev["start"] < win_end
                ],
                key=lambda x: x[0],
            )
            cursor = win_start
            for b_start, b_end in day_busy:
                if b_start - cursor >= duration:
                    proposals.append(build_slot_proposal(cursor, cursor + duration, all_events, title))
                    if len(proposals) >= count:
                        break
                cursor = max(cursor, b_end)

            if len(proposals) < count and (win_end - cursor) >= duration:
                proposals.append(build_slot_proposal(cursor, cursor + duration, all_events, title))

        current_day += timedelta(days=1)

    return proposals[:count]


def check_collision(all_events: list[dict], start_dt: datetime, end_dt: datetime) -> list[dict]:
    return [ev for ev in all_events if ev["start"] < end_dt and ev["end"] > start_dt]


# ---------------------------------------------------------------------------
# FAST LOCAL FALLBACK PARSER + GEMINI PARSER WITH MODEL FALLBACK
# ---------------------------------------------------------------------------
def local_fallback_parser(user_input: str, now: datetime) -> dict | None:
    text = user_input.strip()
    lower = text.lower()

    # Dauer extrahieren (z.B. "70 Min", "1.5 Std", Standard 60 Min)
    duration_min = 60
    dur_min_match = re.search(r"(\d+)\s*(?:min|minuten)\b", lower)
    dur_hr_match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:std|stunde|stunden)\b", lower)
    if dur_min_match:
        duration_min = int(dur_min_match.group(1))
    elif dur_hr_match:
        duration_min = int(float(dur_hr_match.group(1).replace(",", ".")) * 60)

    # Datum extrahieren
    target_date = None
    if "übermorgen" in lower:
        target_date = (now + timedelta(days=2)).date()
    elif "morgen" in lower:
        target_date = (now + timedelta(days=1)).date()
    elif "heute" in lower:
        target_date = now.date()
    else:
        date_match = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(?:(\d{2,4}))?\b|\b(\d{1,2})\.(\d{1,2})\b", text)
        if date_match:
            if date_match.group(1):
                day_val = int(date_match.group(1))
                mon_val = int(date_match.group(2))
                yr_raw = date_match.group(3)
            else:
                day_val = int(date_match.group(4))
                mon_val = int(date_match.group(5))
                yr_raw = None
            yr_val = now.year
            if yr_raw:
                yr_val = int(yr_raw) if len(yr_raw) == 4 else 2000 + int(yr_raw)
            try:
                candidate_d = date(yr_val, mon_val, day_val)
                if not yr_raw and candidate_d < (now.date() - timedelta(days=30)):
                    candidate_d = date(yr_val + 1, mon_val, day_val)
                target_date = candidate_d
            except ValueError:
                target_date = None

    # Uhrzeit extrahieren (z.B. "15:30", "15.30", "10 Uhr")
    target_time = None
    time_match = re.search(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b|\b([01]?\d|2[0-3])\s*uhr\b", lower)
    if time_match:
        if time_match.group(1) is not None:
            target_time = time(int(time_match.group(1)), int(time_match.group(2)))
        else:
            target_time = time(int(time_match.group(3)), 0)

    # Titel bereinigen
    cleaned = re.sub(r"^(?:wann\??|dann\??|trage|erstelle|buche)\s*", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b\d{1,2}\.\d{1,2}\.(?:\d{2,4})?\b|\b\d{1,2}\.\d{1,2}\b", "", cleaned)
    cleaned = re.sub(r"\b(?:[01]?\d|2[0-3])[:.][0-5]\d\b|\b(?:[01]?\d|2[0-3])\s*uhr\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b\d+\s*(?:min|minuten)\b|\b\d+(?:[.,]\d+)?\s*(?:std|stunde|stunden)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:heute|morgen|übermorgen|diese woche|nächste woche|am|um|für|ein|bitte)\b", "", cleaned, flags=re.IGNORECASE)
    title = re.sub(r"\s+", " ", cleaned).strip(" ,.-:!?") or "Termin"

    if lower.startswith("wann"):
        if target_date:
            s_start = datetime.combine(target_date, time(0, 0), tzinfo=TZ)
            if s_start < now:
                s_start = now
            s_end = datetime.combine(target_date, time(23, 59), tzinfo=TZ)
        elif "nächste woche" in lower:
            days_until_mon = (7 - now.weekday()) % 7 or 7
            next_mon = (now + timedelta(days=days_until_mon)).date()
            s_start = datetime.combine(next_mon, time(0, 0), tzinfo=TZ)
            s_end = datetime.combine(next_mon + timedelta(days=6), time(23, 59), tzinfo=TZ)
        else:
            s_start = now
            s_end = now + timedelta(days=7)
        return {
            "intent": "wann",
            "title": title,
            "duration_minutes": duration_min,
            "search_start_iso": s_start.isoformat(),
            "search_end_iso": s_end.isoformat(),
        }

    if lower.startswith("dann") and target_date and target_time:
        t_start = datetime.combine(target_date, target_time, tzinfo=TZ)
        t_end = t_start + timedelta(minutes=duration_min)
        return {
            "intent": "dann",
            "title": title,
            "duration_minutes": duration_min,
            "target_start_iso": t_start.isoformat(),
            "target_end_iso": t_end.isoformat(),
        }

    if any(k in lower for k in ["trage", "erstelle", "buche"]) and target_date and target_time:
        t_start = datetime.combine(target_date, target_time, tzinfo=TZ)
        t_end = t_start + timedelta(minutes=duration_min)
        return {
            "intent": "create",
            "title": title,
            "duration_minutes": duration_min,
            "target_start_iso": t_start.isoformat(),
            "target_end_iso": t_end.isoformat(),
        }

    return None


def get_candidate_gemini_models(client) -> list[str]:
    if "gemini_models_cache" in st.session_state:
        return st.session_state["gemini_models_cache"]

    preferred = ["gemini-3.8-flash"]
    try:
        discovered = []
        for m in client.models.list():
            name = getattr(m, "name", "")
            short = name.replace("models/", "")
            methods = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None) or []
            if "flash" in short and "2.5-flash" not in short and "3.8-flash" != short:
                if not methods or "generateContent" in methods:
                    discovered.append(short)
        preferred.extend(discovered[:2])
    except Exception:
        pass

    st.session_state["gemini_models_cache"] = preferred
    return preferred


def parse_calendar_command_with_gemini(user_input: str, upcoming_events: list[dict]) -> dict:
    now = datetime.now(TZ)
    client = get_gemini_client()
    if client is None:
        fallback = local_fallback_parser(user_input, now)
        return fallback if fallback else {"error": "Bitte hinterlege `GEMINI_API_KEY` in `st.secrets`."}

    tz_offset = now.strftime("%z")
    tz_formatted = f"{tz_offset[:3]}:{tz_offset[3:]}" if len(tz_offset) == 5 else "+01:00"

    events_summary = [
        {
            "id": ev["id"],
            "summary": ev["summary"],
            "start": ev["start"].isoformat(),
            "end": ev["end"].isoformat(),
        }
        for ev in upcoming_events[:50]
    ]

    prompt = f"""
Du bist der KI-Kalenderassistent der App OmniLive.
Aktuelles Datum und Uhrzeit (Europe/Berlin): {now.strftime('%Y-%m-%d %H:%M (%A)')}.

Bestehende Termine in den nächsten Tagen:
{json.dumps(events_summary, ensure_ascii=False)}

Nutzereingabe:
"{user_input}"

Analysiere die Eingabe und gib ausschließlich ein valides JSON-Objekt mit folgender Struktur zurück:
{{
  "intent": "wann" | "dann" | "create" | "update" | "delete" | "info",
  "title": "Titel des Termins (falls genannt, sonst 'Termin')",
  "duration_minutes": 60,
  "search_start_iso": "YYYY-MM-DDTHH:MM:SS{tz_formatted} (für 'wann': Beginn des Suchzeitraums)",
  "search_end_iso": "YYYY-MM-DDTHH:MM:SS{tz_formatted} (für 'wann': Ende des Suchzeitraums, standardmäßig +7 Tage)",
  "target_start_iso": "YYYY-MM-DDTHH:MM:SS{tz_formatted} (für 'dann', 'create' oder 'update')",
  "target_end_iso": "YYYY-MM-DDTHH:MM:SS{tz_formatted} (für 'dann', 'create' oder 'update')",
  "target_event_id": "ID eines bestehenden Termins bei 'update' oder 'delete', sonst null",
  "reply_text": "Kurze, präzise Bestätigung oder Antwort auf Deutsch"
}}

Regeln:
1. Beginnt die Eingabe mit 'Wann?' (oder fragt nach freien Terminvorschlägen): intent = "wann". Extrahiere die gewünschte Dauer in Minuten (Standard 60) und den Zeitraum (falls kein Datum genannt ist: ab jetzt bis in 7 Tagen).
2. Beginnt die Eingabe mit 'Dann?' (oder prüft ein konkretes Datum + Uhrzeit + Dauer): intent = "dann". Setze target_start_iso und target_end_iso exakt.
3. Möchte der Nutzer einen Termin direkt eintragen: intent = "create".
4. Möchte der Nutzer einen bestehenden Termin verschieben/umbenennen: intent = "update" und ordne die passende target_event_id aus der Terminliste zu.
5. Möchte der Nutzer einen bestehenden Termin löschen/absagen: intent = "delete" und ordne die passende target_event_id zu.
6. Bei allgemeinen Fragen zum Kalender: intent = "info".
"""
    last_err = None
    for model_name in get_candidate_gemini_models(client):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            return json.loads(response.text)
        except Exception as exc:
            last_err = exc
            continue

    fallback = local_fallback_parser(user_input, now)
    if fallback:
        return fallback

    return {"error": f"Gemini-Fehler: {last_err}"}


# ---------------------------------------------------------------------------
# SELF-PLANNING / ZIRKEL OF LIFE STORAGE
# ---------------------------------------------------------------------------
def default_history() -> list[dict]:
    today_str = date.today().isoformat()
    return [
        {
            "date": today_str,
            "areas": {
                "Gesundheit": {"value": 7, "goals": "3x Sport pro Woche", "why": "Mehr Energie im Alltag", "actions": "Mo/Mi/Fr 45 Min Training"},
                "Finanzen": {"value": 6, "goals": "Sparquote auf 25% erhöhen", "why": "Langfristige Freiheit", "actions": "Monatlichen Dauerauftrag prüfen"},
                "Freunde": {"value": 7, "goals": "Enge Freunde regelmäßig sehen", "why": "Verbindung & Austausch", "actions": "Jeden zweiten Freitag Abendessen planen"},
                "Hobbys": {"value": 5, "goals": "Wieder mehr Zeit für Kreativität", "why": "Ausgleich zum Beruf", "actions": "Sonntagvormittag 2 Std. blocken"},
                "Beziehung": {"value": 8, "goals": "Bewusste Paarzeit ohne Handy", "why": "Tiefe & Vertrauen stärken", "actions": "Wöchentlicher Date-Abend"},
                "Freude": {"value": 7, "goals": "Mehr Leichtigkeit im Alltag", "why": "Lebensqualität", "actions": "Täglich 15 Min. Reflexion & Dankbarkeit"},
            },
        }
    ]


def load_history() -> list[dict]:
    if "life_history" in st.session_state:
        return st.session_state["life_history"]
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    st.session_state["life_history"] = data
                    return data
        except Exception:
            pass
    st.session_state["life_history"] = default_history()
    return st.session_state["life_history"]


def save_history(history: list[dict]):
    history_sorted = sorted(history, key=lambda x: x["date"])
    st.session_state["life_history"] = history_sorted
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(history_sorted, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# SESSION STATE INITIALIZATION
# ---------------------------------------------------------------------------
if "cal_status_msg" not in st.session_state:
    st.session_state["cal_status_msg"] = "Bereit. Nutze Freitext, `Wann? <Dauer/Zeitraum>` oder `Dann? <Datum Uhrzeit Dauer>`."
if "cal_proposals" not in st.session_state:
    st.session_state["cal_proposals"] = []
if "cal_confirm_candidate" not in st.session_state:
    st.session_state["cal_confirm_candidate"] = None
if "cal_all_events_cache" not in st.session_state:
    st.session_state["cal_all_events_cache"] = []


# ---------------------------------------------------------------------------
# TOP BAR: BRAND NAME + 3 LAYER SELECTOR RIGHT NEXT TO IT
# ---------------------------------------------------------------------------
col_brand, col_nav = st.columns([1.3, 3.7], vertical_alignment="center")
with col_brand:
    st.markdown(
        '<div class="omnilive-brand"><span class="omnilive-dot"></span>OmniLive</div>',
        unsafe_allow_html=True,
    )
with col_nav:
    active_layer = st.radio(
        "Layer",
        options=["Kalender", "Selbstplanung", "Übersicht & Sync"],
        horizontal=True,
        label_visibility="collapsed",
    )

st.markdown("<hr/>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# LAYER 1: MINIMALISTISCHER KALENDER (NUR EINGABEZEILE + ANTWORTFENSTER)
# ---------------------------------------------------------------------------
if active_layer == "Kalender":
    with st.form("calendar_command_form", clear_on_submit=True):
        in_col, btn_col = st.columns([6, 1])
        with in_col:
            user_cmd = st.text_input(
                "Eingabe",
                placeholder="z.B. Wann? 70 Min am 02.12  |  Dann? 02.12 15:30 60 Min Kundentermin  |  Trage morgen 10 Uhr Call ein",
                label_visibility="collapsed",
            )
        with btn_col:
            submitted = st.form_submit_button("Senden", use_container_width=True)

    if submitted and user_cmd.strip():
        now = datetime.now(TZ)
        events, cal_err = fetch_events(now - timedelta(days=1), now + timedelta(days=60))
        if cal_err:
            st.session_state["cal_status_msg"] = f"⚠️ {cal_err}"
            st.session_state["cal_proposals"] = []
            st.session_state["cal_confirm_candidate"] = None
        else:
            st.session_state["cal_all_events_cache"] = events
            parsed = parse_calendar_command_with_gemini(user_cmd.strip(), events)

            if "error" in parsed:
                st.session_state["cal_status_msg"] = f"⚠️ {parsed['error']}"
                st.session_state["cal_proposals"] = []
                st.session_state["cal_confirm_candidate"] = None
            else:
                intent = parsed.get("intent", "info")
                title = parsed.get("title") or "Termin"
                duration_min = int(parsed.get("duration_minutes") or 60)

                if intent == "wann":
                    s_start = (
                        datetime.fromisoformat(parsed["search_start_iso"]).astimezone(TZ)
                        if parsed.get("search_start_iso")
                        else now
                    )
                    s_end = (
                        datetime.fromisoformat(parsed["search_end_iso"]).astimezone(TZ)
                        if parsed.get("search_end_iso")
                        else now + timedelta(days=7)
                    )
                    slots = find_next_free_slots(events, s_start, s_end, duration_min, title, count=3)
                    st.session_state["cal_proposals"] = slots
                    st.session_state["cal_confirm_candidate"] = None
                    if slots:
                        st.session_state["cal_status_msg"] = f"Drei nächste freie Zeitfenster ({duration_min} Min.) – klicke ✓ zum Buchen:"
                    else:
                        st.session_state["cal_status_msg"] = "Im gewünschten Zeitraum wurden keine drei freien Zeitfenster gefunden."

                elif intent == "dann":
                    t_start = datetime.fromisoformat(parsed["target_start_iso"]).astimezone(TZ)
                    t_end = (
                        datetime.fromisoformat(parsed["target_end_iso"]).astimezone(TZ)
                        if parsed.get("target_end_iso")
                        else t_start + timedelta(minutes=duration_min)
                    )
                    dur = int((t_end - t_start).total_seconds() // 60) or duration_min
                    conflicts = check_collision(events, t_start, t_end)
                    if conflicts:
                        alts = find_next_free_slots(events, t_start, t_start + timedelta(days=14), dur, title, count=3)
                        st.session_state["cal_proposals"] = alts
                        st.session_state["cal_confirm_candidate"] = None
                        conflict_names = ", ".join(c["summary"] for c in conflicts)
                        st.session_state["cal_status_msg"] = (
                            f"Überschneidung mit: {conflict_names}. Hier sind drei passende Alternativen:"
                        )
                    else:
                        candidate = build_slot_proposal(t_start, t_end, events, title)
                        st.session_state["cal_confirm_candidate"] = candidate
                        st.session_state["cal_proposals"] = []
                        st.session_state["cal_status_msg"] = "Der gewünschte Zeitraum ist frei. Möchtest du diesen Termin bestätigen?"

                elif intent == "create":
                    t_start = datetime.fromisoformat(parsed["target_start_iso"]).astimezone(TZ)
                    t_end = (
                        datetime.fromisoformat(parsed["target_end_iso"]).astimezone(TZ)
                        if parsed.get("target_end_iso")
                        else t_start + timedelta(minutes=duration_min)
                    )
                    res = create_calendar_event(title, t_start, t_end)
                    st.session_state["cal_proposals"] = []
                    st.session_state["cal_confirm_candidate"] = None
                    if "error" in res:
                        st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                    else:
                        st.session_state["cal_status_msg"] = (
                            f"✓ Eingetragen: **{title}** am {t_start.strftime('%d.%m.%Y')} ({fmt_hhmm(t_start)} – {fmt_hhmm(t_end)})."
                        )

                elif intent == "update":
                    ev_id = parsed.get("target_event_id")
                    if not ev_id:
                        st.session_state["cal_status_msg"] = "Kein passender bestehender Termin zum Ändern gefunden."
                    else:
                        t_start = (
                            datetime.fromisoformat(parsed["target_start_iso"]).astimezone(TZ)
                            if parsed.get("target_start_iso")
                            else None
                        )
                        t_end = (
                            datetime.fromisoformat(parsed["target_end_iso"]).astimezone(TZ)
                            if parsed.get("target_end_iso")
                            else None
                        )
                        res = update_calendar_event(ev_id, parsed.get("title"), t_start, t_end)
                        st.session_state["cal_proposals"] = []
                        st.session_state["cal_confirm_candidate"] = None
                        if "error" in res:
                            st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                        else:
                            st.session_state["cal_status_msg"] = f"✓ Aktualisiert: {parsed.get('reply_text', 'Termin geändert.')}"

                elif intent == "delete":
                    ev_id = parsed.get("target_event_id")
                    if not ev_id:
                        st.session_state["cal_status_msg"] = "Kein passender Termin zum Austragen gefunden."
                    else:
                        res = delete_calendar_event(ev_id)
                        st.session_state["cal_proposals"] = []
                        st.session_state["cal_confirm_candidate"] = None
                        if "error" in res:
                            st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                        else:
                            st.session_state["cal_status_msg"] = f"✓ Ausgetragen: {parsed.get('reply_text', 'Termin gelöscht.')}"

                else:
                    st.session_state["cal_proposals"] = []
                    st.session_state["cal_confirm_candidate"] = None
                    st.session_state["cal_status_msg"] = parsed.get("reply_text", "Verstanden.")

    with st.container(border=True):
        st.markdown(st.session_state["cal_status_msg"])

        cand = st.session_state.get("cal_confirm_candidate")
        if cand:
            c_text, c_ok, c_no = st.columns([6.5, 0.75, 0.75], vertical_alignment="center")
            with c_text:
                st.markdown(f'<div class="slot-card">{cand["formatted"]}</div>', unsafe_allow_html=True)
            with c_ok:
                if st.button("✓", key="confirm_dann_btn", help="Termin eintragen", use_container_width=True):
                    res = create_calendar_event(cand["title"], cand["start"], cand["end"])
                    if "error" in res:
                        st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                    else:
                        st.session_state["cal_status_msg"] = (
                            f"✓ Termin eingetragen: **{cand['title']}** ({cand['formatted']})"
                        )
                        st.session_state["cal_confirm_candidate"] = None
                    st.rerun()
            with c_no:
                if st.button("✕", key="reject_dann_btn", help="Ablehnen & 3 Alternativen anzeigen", use_container_width=True):
                    dur = int((cand["end"] - cand["start"]).total_seconds() // 60)
                    events = st.session_state.get("cal_all_events_cache", [])
                    alts = find_next_free_slots(
                        events,
                        cand["end"],
                        cand["start"] + timedelta(days=14),
                        dur,
                        cand["title"],
                        count=3,
                    )
                    st.session_state["cal_confirm_candidate"] = None
                    st.session_state["cal_proposals"] = alts
                    st.session_state["cal_status_msg"] = "Termin abgelehnt. Hier sind drei Alternativen:"
                    st.rerun()

        proposals = st.session_state.get("cal_proposals", [])
        for idx, prop in enumerate(proposals):
            p_text, p_btn = st.columns([7.2, 0.8], vertical_alignment="center")
            with p_text:
                st.markdown(f'<div class="slot-card">{prop["formatted"]}</div>', unsafe_allow_html=True)
            with p_btn:
                if st.button("✓", key=f"pick_slot_{idx}", help="Diesen Vorschlag buchen", use_container_width=True):
                    res = create_calendar_event(prop["title"], prop["start"], prop["end"])
                    if "error" in res:
                        st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                    else:
                        st.session_state["cal_status_msg"] = (
                            f"✓ Gebucht: **{prop['title']}** — {prop['formatted']}"
                        )
                        st.session_state["cal_proposals"] = []
                    st.rerun()


# ---------------------------------------------------------------------------
# LAYER 2: SELBSTPLANUNG & ZIRKEL OF LIFE
# ---------------------------------------------------------------------------
elif active_layer == "Selbstplanung":
    history = load_history()
    latest_entry = history[-1]
    latest_areas = latest_entry["areas"]

    categories = [a["label"] for a in LIFE_AREAS]
    values = [int(latest_areas[a["key"]]["value"]) for a in LIFE_AREAS]
    colors = [a["color"] for a in LIFE_AREAS]

    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]
    colors_closed = colors + [colors[0]]

    fig_radar = go.Figure()
    fig_radar.add_trace(
        go.Scatterpolar(
            r=values_closed,
            theta=categories_closed,
            fill="toself",
            fillcolor="rgba(148, 163, 184, 0.16)",
            line=dict(color="#CBD5E1", width=2.5),
            marker=dict(size=13, color=colors_closed, line=dict(color="#16181C", width=2)),
            mode="lines+markers",
            name=f"Stand {latest_entry['date']}",
            hovertemplate="<b>%{theta}</b>: %{r} / 10<extra></extra>",
        )
    )
    fig_radar.update_layout(
        polar=dict(
            bgcolor="#1E2025",
            radialaxis=dict(
                visible=True,
                range=[0, 10],
                tickvals=[2, 4, 6, 8, 10],
                tickfont=dict(color="#9CA3AF", size=11),
                gridcolor="#2E323B",
                linecolor="#2E323B",
            ),
            angularaxis=dict(
                tickfont=dict(color="#F3F4F6", size=14),
                gridcolor="#2E323B",
                linecolor="#2E323B",
            ),
        ),
        paper_bgcolor="#16181C",
        plot_bgcolor="#16181C",
        showlegend=False,
        height=410,
        margin=dict(l=50, r=50, t=35, b=35),
    )

    _, center_col, _ = st.columns([1, 2.2, 1])
    with center_col:
        st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})

    st.markdown("<hr/>", unsafe_allow_html=True)

    for area in LIFE_AREAS:
        k = area["key"]
        c = area["color"]
        info = latest_areas[k]
        st.markdown(
            f"""
            <div class="area-row" style="border-left: 4px solid {c};">
                <div>
                    <div class="area-cell-label" style="color: {c}; font-weight: 700;">{k}</div>
                    <div class="area-cell-value"><b>Aktueller Wert:</b> {info['value']} / 10</div>
                </div>
                <div>
                    <div class="area-cell-label">Aktuelle Ziele</div>
                    <div class="area-cell-value">{info['goals'] or '—'}</div>
                </div>
                <div>
                    <div class="area-cell-label">Warum</div>
                    <div class="area-cell-value">{info['why'] or '—'}</div>
                </div>
                <div>
                    <div class="area-cell-label">Maßnahmen</div>
                    <div class="area-cell-value">{info['actions'] or '—'}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<hr/>", unsafe_allow_html=True)

    with st.form("weekly_checkin_form"):
        entry_date = st.date_input("Datum des Wochen-Check-ins", value=date.today())
        new_areas_data = {}

        for area in LIFE_AREAS:
            k = area["key"]
            c = area["color"]
            prev = latest_areas[k]
            st.markdown(f"<span style='color:{c}; font-weight:600;'>● {k}</span>", unsafe_allow_html=True)
            c1, c2, c3, c4 = st.columns([1.1, 1.5, 1.5, 1.6])
            with c1:
                val = st.slider(
                    "Aktueller Wert",
                    min_value=1,
                    max_value=10,
                    value=int(prev["value"]),
                    key=f"slider_{k}",
                )
            with c2:
                goals = st.text_input("Aktuelle Ziele", value=prev["goals"], key=f"goals_{k}")
            with c3:
                why = st.text_input("Warum", value=prev["why"], key=f"why_{k}")
            with c4:
                actions = st.text_input("Maßnahmen", value=prev["actions"], key=f"actions_{k}")

            new_areas_data[k] = {
                "value": val,
                "goals": goals,
                "why": why,
                "actions": actions,
            }

        save_btn = st.form_submit_button("Wocheneintrag speichern", use_container_width=True)
        if save_btn:
            d_str = entry_date.isoformat()
            updated_history = [h for h in history if h["date"] != d_str]
            updated_history.append({"date": d_str, "areas": new_areas_data})
            save_history(updated_history)
            st.rerun()

    st.markdown("<hr/>", unsafe_allow_html=True)

    fig_line = go.Figure()
    dates_x = [entry["date"] for entry in history]

    for area in LIFE_AREAS:
        k = area["key"]
        c = area["color"]
        y_vals = [entry["areas"][k]["value"] for entry in history]
        fig_line.add_trace(
            go.Scatter(
                x=dates_x,
                y=y_vals,
                mode="lines+markers",
                name=k,
                line=dict(color=c, width=2.8),
                marker=dict(size=7, color=c),
            )
        )

    fig_line.update_layout(
        paper_bgcolor="#16181C",
        plot_bgcolor="#1E2025",
        height=340,
        margin=dict(l=30, r=20, t=25, b=30),
        xaxis=dict(
            title="Zeitverlauf",
            color="#9CA3AF",
            gridcolor="#2E323B",
            linecolor="#2E323B",
            type="category",
        ),
        yaxis=dict(
            title="Skala (0–10)",
            range=[0, 10.3],
            dtick=1,
            color="#9CA3AF",
            gridcolor="#2E323B",
            linecolor="#2E323B",
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            font=dict(color="#F3F4F6"),
        ),
    )
    st.plotly_chart(fig_line, use_container_width=True, config={"displayModeBar": False})


# ---------------------------------------------------------------------------
# LAYER 3: ÜBERSICHT & SYNC (GOOGLE KALENDER, PASSWORT-SPERRE & DATEN-BACKUP)
# ---------------------------------------------------------------------------
elif active_layer == "Übersicht & Sync":
    col_left, col_right = st.columns([1.3, 1])

    now = datetime.now(TZ)
    upcoming, cal_err = fetch_events(now, now + timedelta(days=14))

    with col_left:
        st.markdown("#### Kommende Termine (14 Tage)")
        if cal_err:
            st.warning(cal_err)
        elif not upcoming:
            st.caption("Keine Termine in den nächsten 14 Tagen gefunden.")
        else:
            for ev in upcoming:
                st.markdown(
                    f'<div class="slot-card">'
                    f'<b>{ev["start"].strftime("%d.%m.%Y")}</b> &nbsp;|&nbsp; '
                    f'{fmt_hhmm(ev["start"])} – {fmt_hhmm(ev["end"])} &nbsp;|&nbsp; '
                    f'{ev["summary"]}'
                    f"</div>",
                    unsafe_allow_html=True,
                )

    with col_right:
        st.markdown("#### Verbindungsstatus & Schutz")
        gemini_ok = bool(st.secrets.get("GEMINI_API_KEY", ""))
        st.markdown(f"- **Gemini API:** {'Verbunden' if gemini_ok else 'Fehlt in st.secrets'}")
        st.markdown(f"- **Google Kalender:** {'Verbunden' if not cal_err else 'Nicht verbunden'}")
        st.markdown("- **Passwortschutz:** Aktiv")

        if st.button("App jetzt sperren", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

        st.markdown("<hr/>", unsafe_allow_html=True)
        st.markdown("#### Zirkel of Life – Backup & Restore")
        history_json = json.dumps(load_history(), ensure_ascii=False, indent=2)
        st.download_button(
            label="Verlauf als JSON herunterladen",
            data=history_json,
            file_name=f"omnilive_backup_{date.today().isoformat()}.json",
            mime="application/json",
            use_container_width=True,
        )
        uploaded = st.file_uploader("Backup-JSON wiederherstellen", type=["json"])
        if uploaded is not None:
            try:
                restored = json.load(uploaded)
                if isinstance(restored, list) and len(restored) > 0:
                    save_history(restored)
                    st.success("Verlauf erfolgreich wiederhergestellt.")
            except Exception as exc:
                st.error(f"Ungültige Datei: {exc}")
