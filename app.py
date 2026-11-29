import hmac
import json
import os
import re
import time as _time
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from google import genai
from google.genai import types

# ---------------------------------------------------------------------------
# PAGE CONFIG & ANTHRACITE + BLUE ACCENT STYLING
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
    :root, .stApp, input, textarea, select, button {
        accent-color: #3B82F6 !important;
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

    /* Obere Layer-Auswahl neben OmniLive: Blauer Punkt mit weißem Pünktchen */
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] > div {
        flex-direction: row;
        gap: 0.45rem;
        background-color: #1E2025;
        padding: 0.35rem 0.5rem;
        border-radius: 10px;
        border: 1px solid #2E323B;
        width: fit-content;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"] {
        background-color: transparent !important;
        padding: 0.35rem 0.85rem !important;
        border-radius: 7px !important;
        border: 1px solid transparent !important;
        color: #9CA3AF !important;
        font-weight: 500;
        font-size: 0.92rem;
        margin-right: 0 !important;
        transition: all 0.15s ease;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        color: #F3F4F6 !important;
        background-color: rgba(59, 130, 246, 0.10) !important;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {
        background-color: #16181C !important;
        border: 2px solid #4B5563 !important;
        box-shadow: none !important;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked),
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"][aria-checked="true"] {
        background-color: rgba(59, 130, 246, 0.16) !important;
        border: 1px solid #3B82F6 !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child,
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"][aria-checked="true"] > div:first-child {
        background-color: #3B82F6 !important;
        border-color: #3B82F6 !important;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) > div:first-child > div,
    div[data-testid="stAppViewContainer"] div[data-testid="stRadio"] label[data-baseweb="radio"][aria-checked="true"] > div:first-child > div {
        background-color: #FFFFFF !important;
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

    /* Eingabefelder in allen Masken: Blau statt Rot */
    div[data-testid="stAppViewContainer"] div[data-baseweb="input"],
    div[data-testid="stAppViewContainer"] div[data-baseweb="base-input"],
    div[data-testid="stAppViewContainer"] div[data-baseweb="textarea"],
    div[data-testid="stAppViewContainer"] div[data-baseweb="select"] > div {
        background-color: #1E2025 !important;
        border: 1px solid #2E323B !important;
        border-radius: 10px !important;
        box-shadow: none !important;
        outline: none !important;
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    div[data-testid="stAppViewContainer"] div[data-baseweb="input"]:focus-within,
    div[data-testid="stAppViewContainer"] div[data-baseweb="base-input"]:focus-within,
    div[data-testid="stAppViewContainer"] div[data-baseweb="textarea"]:focus-within,
    div[data-testid="stAppViewContainer"] div[data-baseweb="select"] > div:focus-within,
    div[data-testid="stAppViewContainer"] div[data-testid="stTextInput"] > div > div:focus-within,
    div[data-testid="stAppViewContainer"] div[data-testid="stDateInput"] > div > div:focus-within {
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 1px #3B82F6 !important;
        outline: none !important;
    }
    div[data-testid="stAppViewContainer"] .stTextInput input,
    div[data-testid="stAppViewContainer"] .stTextArea textarea,
    div[data-testid="stAppViewContainer"] .stDateInput input {
        background-color: #1E2025 !important;
        color: #F3F4F6 !important;
        box-shadow: none !important;
        outline: none !important;
    }

    /* Schieberegler in Blau */
    div[data-testid="stAppViewContainer"] div[data-testid="stSlider"] [role="slider"] {
        background-color: #3B82F6 !important;
        border: 2px solid #93C5FD !important;
        box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25) !important;
    }
    div[data-testid="stAppViewContainer"] div[data-testid="stSlider"] [data-testid="stSliderThumbValue"] {
        color: #60A5FA !important;
    }
    div[data-testid="stAppViewContainer"] div[data-baseweb="slider"] > div > div > div:first-child {
        background-color: #3B82F6 !important;
    }

    /* Buttons in Blau */
    div[data-testid="stAppViewContainer"] .stButton > button,
    div[data-testid="stAppViewContainer"] .stFormSubmitButton > button,
    div[data-testid="stAppViewContainer"] .stDownloadButton > button {
        background-color: #262930 !important;
        color: #F3F4F6 !important;
        border: 1px solid #353A45 !important;
        border-radius: 8px !important;
        font-weight: 500;
        transition: all 0.15s ease;
    }
    div[data-testid="stAppViewContainer"] .stButton > button:hover,
    div[data-testid="stAppViewContainer"] .stFormSubmitButton > button:hover,
    div[data-testid="stAppViewContainer"] .stDownloadButton > button:hover {
        background-color: rgba(59, 130, 246, 0.18) !important;
        border-color: #3B82F6 !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stAppViewContainer"] .stButton > button:focus,
    div[data-testid="stAppViewContainer"] .stButton > button:active,
    div[data-testid="stAppViewContainer"] .stFormSubmitButton > button:focus,
    div[data-testid="stAppViewContainer"] .stFormSubmitButton > button:active,
    div[data-testid="stAppViewContainer"] .stDownloadButton > button:focus,
    div[data-testid="stAppViewContainer"] .stDownloadButton > button:active {
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 1px #3B82F6 !important;
        color: #FFFFFF !important;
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
# PASSWORD PROTECTION GATE (FAIL-CLOSED, KEIN PASSWORT IM QUELLCODE)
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
                expected_pw = str(st.secrets.get("APP_PASSWORD", "")).strip()
                if not expected_pw:
                    st.error("`APP_PASSWORD` ist in `st.secrets` nicht hinterlegt. Zugang gesperrt.")
                elif hmac.compare_digest(pw_input, expected_pw):
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    _time.sleep(2.5)
                    st.error("Falsches Passwort.")

    st.stop()


require_authentication()


# ---------------------------------------------------------------------------
# GOOGLE CALENDAR APPS SCRIPT BRIDGE
# ---------------------------------------------------------------------------
def call_calendar_script(payload: dict) -> dict:
    script_url = str(st.secrets.get("CALENDAR_SCRIPT_URL", "")).strip()
    if not script_url or "HIER_DEINE" in script_url:
        return {"error": "Bitte hinterlege `CALENDAR_SCRIPT_URL` in `st.secrets`."}
    app_secret = str(st.secrets.get("APP_PASSWORD", "")).strip()
    if not app_secret:
        return {"error": "Bitte hinterlege `APP_PASSWORD` in `st.secrets`."}
    payload["secret"] = app_secret
    try:
        resp = requests.post(script_url, json=payload, timeout=12)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            return {"error": f"Unerwartete Antwort vom Kalender-Skript: {data}"}
        return data
    except Exception as exc:
        return {"error": f"Kalender-Verbindungsfehler: {exc}"}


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
# SLOT CALCULATION & FORMATTING ENGINE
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
        "title": title or "Termin",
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
# FAST LOCAL PARSER + ULTRA-LEAN GEMINI (thinking_level="low")
# ---------------------------------------------------------------------------
WEEKDAY_MAP = {
    "montag": 0,
    "dienstag": 1,
    "mittwoch": 2,
    "donnerstag": 3,
    "freitag": 4,
    "samstag": 5,
    "sonntag": 6,
}


def parse_input_locally(user_input: str, now: datetime) -> dict | None:
    text = user_input.strip()
    lower = text.lower()

    if any(w in lower for w in ["lösch", "absag", "entfern", "stornier", "verschieb", "änder"]):
        return None

    duration_min = 60
    has_duration = False
    m_min = re.search(r"\b(\d+)\s*(?:min|minuten)\b", lower)
    m_hr = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(?:std|stunde|stunden)\b", lower)
    if m_min:
        duration_min = int(m_min.group(1))
        has_duration = True
    elif m_hr:
        duration_min = int(float(m_hr.group(1).replace(",", ".")) * 60)
        has_duration = True

    target_date = None
    is_next_week = "nächste woche" in lower

    if "übermorgen" in lower:
        target_date = (now + timedelta(days=2)).date()
    elif "morgen" in lower:
        target_date = (now + timedelta(days=1)).date()
    elif "heute" in lower:
        target_date = now.date()
    else:
        for wd_name, wd_idx in WEEKDAY_MAP.items():
            if re.search(rf"\b{wd_name}\b", lower):
                delta_days = (wd_idx - now.weekday()) % 7
                if delta_days == 0 and is_next_week:
                    delta_days = 7
                elif is_next_week and delta_days < 7:
                    delta_days += 7
                target_date = (now + timedelta(days=delta_days)).date()
                break

    if target_date is None:
        m_date = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(?:(\d{2,4}))?\b|\b(\d{1,2})\.(\d{1,2})\b", text)
        if m_date:
            if m_date.group(1):
                d_val, mo_val, y_raw = int(m_date.group(1)), int(m_date.group(2)), m_date.group(3)
            else:
                d_val, mo_val, y_raw = int(m_date.group(4)), int(m_date.group(5)), None
            y_val = now.year if not y_raw else (int(y_raw) if len(y_raw) == 4 else 2000 + int(y_raw))
            try:
                cand = date(y_val, mo_val, d_val)
                if not y_raw and cand < (now.date() - timedelta(days=30)):
                    cand = date(y_val + 1, mo_val, d_val)
                target_date = cand
            except ValueError:
                target_date = None

    target_time = None
    m_time = re.search(
        r"\b([01]?\d|2[0-3]):([0-5]\d)\s*(?:uhr)?\b"
        r"|\b([01]?\d|2[0-3])\.([0-5]\d)\s*uhr\b"
        r"|\bum\s+([01]?\d|2[0-3])(?:[:.]([0-5]\d))?\b"
        r"|\b([01]?\d|2[0-3])\s*uhr\b",
        lower,
    )
    if m_time:
        if m_time.group(1) is not None:
            target_time = time(int(m_time.group(1)), int(m_time.group(2)))
        elif m_time.group(3) is not None:
            target_time = time(int(m_time.group(3)), int(m_time.group(4)))
        elif m_time.group(5) is not None:
            target_time = time(int(m_time.group(5)), int(m_time.group(6) or 0))
        elif m_time.group(7) is not None:
            target_time = time(int(m_time.group(7)), 0)

    cleaned = re.sub(r"^(?:wann\??|dann\??|trage|erstelle|buche|plane)\s*", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b\d{1,2}\.\d{1,2}\.(?:\d{2,4})?\b|\b\d{1,2}\.\d{1,2}\b", "", cleaned)
    cleaned = re.sub(
        r"\b(?:[01]?\d|2[0-3]):[0-5]\d\s*(?:uhr)?\b|\b(?:[01]?\d|2[0-3])\.[0-5]\d\s*uhr\b|\bum\s+(?:[01]?\d|2[0-3])(?:[:.][0-5]\d)?\b|\b(?:[01]?\d|2[0-3])\s*uhr\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\b\d+\s*(?:min|minuten)\b|\b\d+(?:[.,]\d+)?\s*(?:std|stunde|stunden)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\b(?:heute|morgen|übermorgen|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag|diese woche|nächste woche|am|um|für|ein|bitte)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    title = re.sub(r"\s+", " ", cleaned).strip(" ,.-:!?") or "Termin"

    if target_time is not None:
        if target_date is None:
            cand_dt = datetime.combine(now.date(), target_time, tzinfo=TZ)
            target_date = now.date() if cand_dt > now else (now + timedelta(days=1)).date()
        t_start = datetime.combine(target_date, target_time, tzinfo=TZ)
        t_end = t_start + timedelta(minutes=duration_min)
        return {
            "modus": "option2",
            "titel": title,
            "dauer_min": duration_min,
            "target_start": t_start,
            "target_end": t_end,
        }

    if has_duration or target_date is not None or is_next_week or lower.startswith("wann") or len(title) >= 2:
        if target_date is not None:
            s_start = datetime.combine(target_date, time(0, 0), tzinfo=TZ)
            if s_start < now:
                s_start = now
            s_end = datetime.combine(target_date, time(23, 59), tzinfo=TZ)
        elif is_next_week:
            days_mon = (7 - now.weekday()) % 7 or 7
            next_mon = (now + timedelta(days=days_mon)).date()
            s_start = datetime.combine(next_mon, time(0, 0), tzinfo=TZ)
            s_end = datetime.combine(next_mon + timedelta(days=6), time(23, 59), tzinfo=TZ)
        else:
            s_start = now
            s_end = now + timedelta(days=14)
        return {
            "modus": "option1",
            "titel": title,
            "dauer_min": duration_min,
            "search_start": s_start,
            "search_end": s_end,
        }

    return None


def parse_with_minimal_gemini(user_input: str, upcoming_events: list[dict]) -> dict:
    now = datetime.now(TZ)
    fast = parse_input_locally(user_input, now)
    if fast is not None:
        return fast

    api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    if not api_key:
        return {"error": "Bitte hinterlege `GEMINI_API_KEY` in `st.secrets`."}

    client = genai.Client(api_key=api_key)
    short_events = [
        {"id": ev["id"], "titel": ev["summary"], "datum": ev["start"].strftime("%Y-%m-%d"), "uhrzeit": ev["start"].strftime("%H:%M")}
        for ev in upcoming_events[:25]
    ]

    prompt = (
        f"Heute: {now.strftime('%Y-%m-%d %H:%M (%A)')}.\n"
        f"Termine: {json.dumps(short_events, ensure_ascii=False)}\n"
        f"Eingabe: \"{user_input}\"\n"
        "Antworte als JSON: "
        '{"modus":"option1|option2|update|delete|info","titel":"...","datum":"YYYY-MM-DD oder null",'
        '"uhrzeit":"HH:MM oder null","dauer_min":60,"event_id":"ID oder null","antwort":"Kurzer Text"}\n'
        "Regel: Ohne Uhrzeit -> option1. Mit Datum+Uhrzeit -> option2."
    )

    try:
        gen_config = types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0,
            thinking_config=types.ThinkingConfig(thinking_level="low"),
        )
    except Exception:
        gen_config = types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0,
        )

    try:
        resp = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config=gen_config,
        )
        raw = json.loads(resp.text)
        if isinstance(raw, list) and raw:
            raw = raw[0]

        modus = raw.get("modus", "info")
        titel = raw.get("titel") or "Termin"
        dauer = int(raw.get("dauer_min") or 60)
        d_str = raw.get("datum")
        t_str = raw.get("uhrzeit")

        parsed_d = date.fromisoformat(d_str) if d_str else None
        parsed_t = time.fromisoformat(t_str) if t_str else None

        if modus == "option2" and parsed_t:
            use_d = parsed_d or now.date()
            t_start = datetime.combine(use_d, parsed_t, tzinfo=TZ)
            return {
                "modus": "option2",
                "titel": titel,
                "dauer_min": dauer,
                "target_start": t_start,
                "target_end": t_start + timedelta(minutes=dauer),
            }
        if modus == "option1":
            s_start = datetime.combine(parsed_d, time(0, 0), tzinfo=TZ) if parsed_d else now
            if s_start < now:
                s_start = now
            s_end = datetime.combine(parsed_d, time(23, 59), tzinfo=TZ) if parsed_d else now + timedelta(days=14)
            return {
                "modus": "option1",
                "titel": titel,
                "dauer_min": dauer,
                "search_start": s_start,
                "search_end": s_end,
            }
        if modus == "update":
            new_start = datetime.combine(parsed_d, parsed_t, tzinfo=TZ) if (parsed_d and parsed_t) else None
            new_end = (new_start + timedelta(minutes=dauer)) if new_start else None
            return {
                "modus": "update",
                "titel": titel,
                "event_id": raw.get("event_id"),
                "target_start": new_start,
                "target_end": new_end,
                "antwort": raw.get("antwort", "Termin aktualisiert."),
            }
        if modus == "delete":
            return {
                "modus": "delete",
                "event_id": raw.get("event_id"),
                "antwort": raw.get("antwort", "Termin gelöscht."),
            }
        return {"modus": "info", "antwort": raw.get("antwort") or "Verstanden."}
    except Exception as exc:
        return {"error": f"Gemini-Fehler: {exc}"}


# ---------------------------------------------------------------------------
# SELF-PLANNING / ZIRKEL OF LIFE STORAGE (KEINE VOREINSTELLUNGEN)
# ---------------------------------------------------------------------------
def load_history() -> list[dict]:
    if "life_history" in st.session_state:
        return st.session_state["life_history"]
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    st.session_state["life_history"] = data
                    return data
        except Exception:
            pass
    st.session_state["life_history"] = []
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
    st.session_state["cal_status_msg"] = (
        "Bereit. **Option 1:** z. B. `70 Min Kundentermin am 02.12` (Vorschläge) · "
        "**Option 2:** z. B. `02.12 15:30 60 Min Kundentermin` (Bestätigung / Alternativen)."
    )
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
        options=["Kalender", "Selbstplanung", "Kerndaten"],
        horizontal=True,
        label_visibility="collapsed",
    )

st.markdown("<hr/>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# LAYER 1: MINIMALISTISCHER KALENDER
# ---------------------------------------------------------------------------
if active_layer == "Kalender":
    with st.form("calendar_command_form", clear_on_submit=True):
        in_col, btn_col = st.columns([6, 1])
        with in_col:
            user_cmd = st.text_input(
                "Eingabe",
                placeholder="Option 1: 70 Min Kundentermin am 02.12  |  Option 2: 02.12 15:30 60 Min Kundentermin",
                label_visibility="collapsed",
            )
        with btn_col:
            submitted = st.form_submit_button("Senden", use_container_width=True)

    if submitted:
        clean_cmd = (user_cmd or "").strip()
        if not clean_cmd:
            st.session_state["cal_status_msg"] = "Bitte gib zuerst eine Aktivität mit Dauer oder einen konkreten Termin ein."
        else:
            with st.spinner("Prüfe Kalender ..."):
                now = datetime.now(TZ)
                events, cal_err = fetch_events(now - timedelta(days=1), now + timedelta(days=60))
                if cal_err:
                    st.session_state["cal_status_msg"] = f"⚠️ {cal_err}"
                    st.session_state["cal_proposals"] = []
                    st.session_state["cal_confirm_candidate"] = None
                else:
                    st.session_state["cal_all_events_cache"] = events
                    parsed = parse_with_minimal_gemini(clean_cmd, events)

                    if "error" in parsed:
                        st.session_state["cal_status_msg"] = f"⚠️ {parsed['error']}"
                        st.session_state["cal_proposals"] = []
                        st.session_state["cal_confirm_candidate"] = None
                    else:
                        modus = parsed.get("modus", "info")
                        titel = parsed.get("titel") or "Termin"
                        dauer = int(parsed.get("dauer_min") or 60)

                        if modus == "option1":
                            s_start = parsed.get("search_start") or now
                            s_end = parsed.get("search_end") or (now + timedelta(days=14))
                            slots = find_next_free_slots(events, s_start, s_end, dauer, titel, count=3)
                            st.session_state["cal_proposals"] = slots
                            st.session_state["cal_confirm_candidate"] = None
                            if slots:
                                st.session_state["cal_status_msg"] = (
                                    f"Drei passende Zeitfenster für **{titel}** ({dauer} Min.) – klicke ✓ zum Buchen:"
                                )
                            else:
                                st.session_state["cal_status_msg"] = (
                                    f"Im gewünschten Zeitraum wurden keine freien {dauer}-Minuten-Fenster gefunden."
                                )

                        elif modus == "option2":
                            t_start = parsed["target_start"]
                            t_end = parsed["target_end"]
                            conflicts = check_collision(events, t_start, t_end)
                            if conflicts:
                                alts = find_next_free_slots(events, t_start, t_start + timedelta(days=14), dauer, titel, count=3)
                                st.session_state["cal_proposals"] = alts
                                st.session_state["cal_confirm_candidate"] = None
                                conflict_names = ", ".join(c["summary"] for c in conflicts)
                                st.session_state["cal_status_msg"] = (
                                    f"Überschneidung mit: **{conflict_names}**. Hier sind drei passende Alternativen:"
                                )
                            else:
                                candidate = build_slot_proposal(t_start, t_end, events, titel)
                                st.session_state["cal_confirm_candidate"] = candidate
                                st.session_state["cal_proposals"] = []
                                st.session_state["cal_status_msg"] = (
                                    f"Der Zeitraum für **{titel}** ist frei. Möchtest du diesen Termin bestätigen?"
                                )

                        elif modus == "update":
                            ev_id = parsed.get("event_id")
                            if not ev_id:
                                st.session_state["cal_status_msg"] = "Kein passender bestehender Termin zum Ändern gefunden."
                            else:
                                res = update_calendar_event(ev_id, titel, parsed.get("target_start"), parsed.get("target_end"))
                                st.session_state["cal_proposals"] = []
                                st.session_state["cal_confirm_candidate"] = None
                                if "error" in res:
                                    st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                                else:
                                    st.session_state["cal_status_msg"] = f"✓ {parsed.get('antwort', 'Termin geändert.')}"

                        elif modus == "delete":
                            ev_id = parsed.get("event_id")
                            if not ev_id:
                                st.session_state["cal_status_msg"] = "Kein passender Termin zum Austragen gefunden."
                            else:
                                res = delete_calendar_event(ev_id)
                                st.session_state["cal_proposals"] = []
                                st.session_state["cal_confirm_candidate"] = None
                                if "error" in res:
                                    st.session_state["cal_status_msg"] = f"⚠️ {res['error']}"
                                else:
                                    st.session_state["cal_status_msg"] = f"✓ {parsed.get('antwort', 'Termin gelöscht.')}"

                        else:
                            st.session_state["cal_proposals"] = []
                            st.session_state["cal_confirm_candidate"] = None
                            st.session_state["cal_status_msg"] = parsed.get("antwort", "Verstanden.")

    with st.container(border=True):
        st.markdown(st.session_state["cal_status_msg"])

        cand = st.session_state.get("cal_confirm_candidate")
        if cand:
            c_text, c_ok, c_no = st.columns([6.5, 0.75, 0.75], vertical_alignment="center")
            with c_text:
                st.markdown(f'<div class="slot-card">{cand["formatted"]}</div>', unsafe_allow_html=True)
            with c_ok:
                if st.button("✓", key="confirm_opt2_btn", help="Termin eintragen", use_container_width=True):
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
                if st.button("✕", key="reject_opt2_btn", help="Ablehnen & 3 Alternativen anzeigen", use_container_width=True):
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
# LAYER 2: SELBSTPLANUNG & ZIRKEL OF LIFE (SAUBERER START OHNE DUMMY-DATEN)
# ---------------------------------------------------------------------------
elif active_layer == "Selbstplanung":
    history = load_history()
    has_entries = len(history) > 0

    if "selfplan_flash" in st.session_state:
        st.success(st.session_state.pop("selfplan_flash"))

    if not has_entries:
        st.info(
            "Noch kein Eintrag vorhanden. Erfasse unten deinen ersten echten Stand – "
            "er wird direkt im Zirkel of Life visualisiert und unter **Kerndaten** hinterlegt."
        )

    categories = [a["label"] for a in LIFE_AREAS]
    colors = [a["color"] for a in LIFE_AREAS]
    if has_entries:
        latest_entry = history[-1]
        latest_areas = latest_entry["areas"]
        values = [int(latest_areas[a["key"]]["value"]) for a in LIFE_AREAS]
        trace_name = f"Stand {latest_entry['date']}"
    else:
        latest_areas = None
        values = [0 for _ in LIFE_AREAS]
        trace_name = "Noch kein Eintrag"

    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]
    colors_closed = colors + [colors[0]]

    fig_radar = go.Figure()
    fig_radar.add_trace(
        go.Scatterpolar(
            r=values_closed,
            theta=categories_closed,
            fill="toself",
            fillcolor="rgba(59, 130, 246, 0.16)",
            line=dict(color="#60A5FA", width=2.5),
            marker=dict(size=13, color=colors_closed, line=dict(color="#16181C", width=2)),
            mode="lines+markers",
            name=trace_name,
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
        height=400,
        margin=dict(l=50, r=50, t=30, b=30),
    )

    _, center_col, _ = st.columns([1, 2.2, 1])
    with center_col:
        st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})

    st.markdown("<hr/>", unsafe_allow_html=True)

    with st.form("weekly_checkin_form"):
        entry_date = st.date_input("Datum des Eintrags", value=date.today())
        new_areas_data = {}

        for area in LIFE_AREAS:
            k = area["key"]
            c = area["color"]
            prev = latest_areas[k] if latest_areas else {"value": 5, "goals": "", "why": "", "actions": ""}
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
                goals = st.text_input(
                    "Aktuelle Ziele",
                    value=prev["goals"],
                    placeholder="Ziel definieren ...",
                    key=f"goals_{k}",
                )
            with c3:
                why = st.text_input(
                    "Warum",
                    value=prev["why"],
                    placeholder="Beweggrund ...",
                    key=f"why_{k}",
                )
            with c4:
                actions = st.text_input(
                    "Maßnahmen",
                    value=prev["actions"],
                    placeholder="Konkrete Schritte ...",
                    key=f"actions_{k}",
                )

            new_areas_data[k] = {
                "value": val,
                "goals": goals.strip(),
                "why": why.strip(),
                "actions": actions.strip(),
            }

        save_btn = st.form_submit_button("Eintrag speichern & in Kerndaten hinterlegen", use_container_width=True)
        if save_btn:
            d_str = entry_date.isoformat()
            updated_history = [h for h in history if h["date"] != d_str]
            updated_history.append({"date": d_str, "areas": new_areas_data})
            save_history(updated_history)
            st.session_state["selfplan_flash"] = f"✓ Eintrag vom {d_str} gespeichert und unter **Kerndaten** hinterlegt."
            st.rerun()

    if has_entries:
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
            height=330,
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
# LAYER 3: KERNDATEN (HINTERLEGTE EINTRÄGE & STRUKTURIERTE ÜBERSICHT)
# ---------------------------------------------------------------------------
elif active_layer == "Kerndaten":
    history = load_history()

    if not history:
        st.info(
            "Noch keine Kerndaten hinterlegt. Gehe auf **Selbstplanung** und speichere dort deinen ersten echten Eintrag."
        )
    else:
        available_dates = [entry["date"] for entry in reversed(history)]
        sel_col, exp_col = st.columns([2.2, 1.2], vertical_alignment="bottom")
        with sel_col:
            selected_date = st.selectbox(
                "Hinterlegter Eintrag (Datum)",
                options=available_dates,
                index=0,
            )
        with exp_col:
            history_json = json.dumps(history, ensure_ascii=False, indent=2)
            st.download_button(
                label="Kerndaten als JSON sichern",
                data=history_json,
                file_name=f"omnilive_kerndaten_{date.today().isoformat()}.json",
                mime="application/json",
                use_container_width=True,
            )

        selected_entry = next(e for e in history if e["date"] == selected_date)
        areas_data = selected_entry["areas"]

        st.markdown("<hr/>", unsafe_allow_html=True)

        for area in LIFE_AREAS:
            k = area["key"]
            c = area["color"]
            info = areas_data.get(k, {"value": 0, "goals": "", "why": "", "actions": ""})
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
        st.markdown("#### Alle hinterlegten Einträge im Überblick")
        rows = []
        for entry in reversed(history):
            for area in LIFE_AREAS:
                k = area["key"]
                info = entry["areas"].get(k, {})
                rows.append(
                    {
                        "Datum": entry["date"],
                        "Lebensbereich": k,
                        "Wert": f"{info.get('value', '—')} / 10",
                        "Aktuelle Ziele": info.get("goals") or "—",
                        "Warum": info.get("why") or "—",
                        "Maßnahmen": info.get("actions") or "—",
                    }
                )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with st.expander("Sicherung wiederherstellen (JSON-Import)"):
        uploaded = st.file_uploader("Vorhandene Kerndaten-JSON laden", type=["json"])
        if uploaded is not None:
            try:
                restored = json.load(uploaded)
                if isinstance(restored, list) and len(restored) > 0:
                    save_history(restored)
                    st.success("Kerndaten erfolgreich wiederhergestellt.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Ungültige Datei: {exc}")
