import base64
import threading
from pathlib import Path

import joblib
import numpy as np
import streamlit as st

from utils import (
    explain_crop_choice,
    fetch_weather_data,
    get_crop_display_name,
    get_crop_market_price,
    get_disease_advisory,
    get_fertilizer_recommendation,
    get_organic_farming_plan,
    get_state_specific_advice,
    get_suitability_feedback,
    get_weather_alerts,
    translate_text,
)


try:
    import pyttsx3
except Exception:
    pyttsx3 = None


STATES = ["Andhra Pradesh", "Punjab", "Tamil Nadu"]
SEASONS = ["Kharif", "Rabi", "Summer"]
SOIL_TYPES = ["Black", "Red", "Alluvial"]
LANGUAGES = ["English", "Telugu", "Hindi", "Tamil", "Kannada"]
QUICK_MODE_DEFAULTS = {
    "Black": {"n": 70, "p": 45, "k": 55},
    "Red": {"n": 50, "p": 40, "k": 45},
    "Alluvial": {"n": 65, "p": 50, "k": 60},
}

# Simple visual mapping keeps the result card crop-specific without adding heavy assets.
CROP_EMOJIS = {
    "Rice": "🌾",
    "Maize": "🌽",
    "Banana": "🍌",
    "Cotton": "🌿",
    "Mango": "🥭",
    "Apple": "🍎",
    "Orange": "🍊",
    "Papaya": "🍈",
    "Coconut": "🥥",
    "Grapes": "🍇",
    "Watermelon": "🍉",
    "Muskmelon": "🍈",
    "Pomegranate": "🍎",
    "Coffee": "☕",
    "Chickpea": "🫘",
    "Kidneybeans": "🫘",
    "Pigeonpeas": "🌱",
    "Mothbeans": "🌱",
    "Mungbean": "🌱",
    "Blackgram": "🌱",
    "Lentil": "🌱",
    "Jute": "🌿",
}

# Optional image placeholders; add local paths or URLs later if you want richer visuals.
CROP_IMAGES = {
    "Rice": None,
    "Maize": None,
    "Banana": None,
}


LOGO_PATH = Path("assets/agrismart-logo.png")


def get_logo_data_uri():
    logo_bytes = LOGO_PATH.read_bytes()
    encoded_logo = base64.b64encode(logo_bytes).decode("ascii")
    return f"data:image/png;base64,{encoded_logo}"


st.set_page_config(page_title="AgriSmart | Crop Advisor", page_icon=str(LOGO_PATH), layout="wide")
initial_language = st.session_state.get("selected_language", "English")
logo_data_uri = get_logo_data_uri()

st.markdown(
    """
    <style>
    :root {
        --leaf: #24533a;
        --leaf-2: #3f7b55;
        --field: #b9872f;
        --clay: #b75f3b;
        --sky: #dcebf2;
        --ink: #17251d;
        --muted: #667267;
        --paper: #fffdf7;
        --paper-2: #f5f0e6;
        --line: rgba(36, 83, 58, 0.14);
        --shadow: 0 18px 42px rgba(38, 65, 47, 0.13);
    }

    [data-testid="stAppViewContainer"] {
        background:
            linear-gradient(115deg, rgba(220, 235, 242, 0.88), transparent 34%),
            linear-gradient(245deg, rgba(183, 95, 59, 0.12), transparent 38%),
            linear-gradient(180deg, #fbf8f0 0%, #edf5ed 52%, #f8f2e7 100%);
    }

    .stApp {
        color: var(--ink);
        font-family: "Segoe UI", "Trebuchet MS", sans-serif;
    }

    .stApp, .stApp p, .stApp li, .stApp span, .stMarkdown, .stMarkdown p, .stCaption, .stAlert, .stText, div {
        color: black;
    }

    [data-testid="stToolbarActions"],
    [data-testid="stAppDeployButton"],
    [data-testid="stMainMenu"],
    [data-testid="stMainMenuButton"],
    [data-testid="stToolbarActions"] *,
    [data-testid="stAppDeployButton"] *,
    [data-testid="stMainMenu"] *,
    [data-testid="stMainMenuButton"] * {
        color: white !important;
    }

    [data-testid="stToolbarActions"] svg,
    [data-testid="stAppDeployButton"] svg,
    [data-testid="stMainMenu"] svg,
    [data-testid="stMainMenuButton"] svg {
        fill: white !important;
    }

    h1, h2, h3, h4, h5, h6, .stSubheader, .stHeader {
        color: #10281a !important;
    }

    .block-container {
        max-width: 1200px;
        padding-top: 1.7rem;
        padding-bottom: 2.4rem;
    }

    .main-header {
        background:
            linear-gradient(90deg, rgba(14, 44, 29, 0.92), rgba(30, 90, 55, 0.84) 50%, rgba(184, 129, 45, 0.78)),
            url("https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1600&q=80");
        background-size: cover;
        background-position: center;
        border: 1px solid rgba(255, 255, 255, 0.24);
        border-radius: 8px;
        padding: 34px 36px;
        color: #fdfbf4;
        text-align: left;
        font-family: Georgia, "Times New Roman", serif;
        font-size: clamp(2.25rem, 4vw, 4.25rem);
        font-weight: 700;
        letter-spacing: 0;
        text-shadow: 0 2px 14px rgba(0, 0, 0, 0.18);
        box-shadow: 0 24px 60px rgba(24, 50, 33, 0.2);
        margin-bottom: 24px;
        position: relative;
        overflow: hidden;
        min-height: 300px;
        display: flex;
        align-items: flex-end;
    }

    .hero-brand-wrap {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 2rem;
        flex-wrap: wrap;
        position: relative;
        z-index: 1;
        width: 100%;
    }

    .hero-copy {
        flex: 1 1 360px;
        min-width: 280px;
        max-width: 760px;
        line-height: 1.04;
    }

    .brand-logo {
        width: min(270px, 42vw);
        height: auto;
        flex: 0 0 auto;
        border-radius: 8px;
        box-shadow: 0 18px 32px rgba(0, 0, 0, 0.2);
        background: rgba(255, 255, 255, 0.95);
    }

    .main-header::after {
        content: "";
        position: absolute;
        inset: 0;
        background:
            linear-gradient(180deg, transparent 0%, rgba(7, 26, 16, 0.46) 100%),
            radial-gradient(circle at 85% 18%, rgba(255, 255, 255, 0.22), transparent 28%);
        pointer-events: none;
    }

    .main-header,
    .main-header * {
        color: #fffdf4 !important;
    }

    .hero-eyebrow {
        font-family: "Segoe UI", "Trebuchet MS", sans-serif;
        font-size: 0.82rem;
        font-weight: 800;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        margin-bottom: 0.7rem;
        color: #ffe2a6 !important;
    }

    .hero-title {
        max-width: 780px;
    }

    .hero-badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.55rem;
        margin-top: 1.2rem;
        font-family: "Segoe UI", "Trebuchet MS", sans-serif;
    }

    .hero-badge {
        border: 1px solid rgba(255, 255, 255, 0.28);
        background: rgba(255, 255, 255, 0.14);
        border-radius: 8px;
        padding: 0.48rem 0.7rem;
        font-size: 0.9rem;
        font-weight: 800;
        backdrop-filter: blur(8px);
    }

    [data-testid="column"] {
        min-width: 0;
    }

    [data-testid="column"] h3 {
        color: var(--leaf);
        font-family: Georgia, "Times New Roman", serif;
        font-size: 1.35rem;
        margin: 0.35rem 0 0.5rem 0;
        letter-spacing: 0;
        display: block;
        padding: 0;
    }

    .prediction-box {
        margin-top: 1rem;
        padding: 34px 30px;
        text-align: center;
        border-radius: 8px;
        border: 1px solid var(--line);
        background:
            linear-gradient(135deg, rgba(63, 123, 85, 0.12), rgba(184, 129, 45, 0.12)),
            var(--paper);
        box-shadow: var(--shadow);
        position: relative;
        overflow: hidden;
    }

    .prediction-box p {
        color: var(--ink);
    }

    .crop-text {
        font-size: clamp(2.5rem, 4vw, 4.35rem);
        color: var(--leaf);
        font-family: Georgia, "Times New Roman", serif;
        font-weight: 800;
        letter-spacing: 0;
        margin: 0.35rem 0 0.7rem;
        text-shadow: 0 1px 0 rgba(255, 255, 255, 0.7);
    }

    .advisory-card {
        margin-top: 1rem;
        padding: 22px 22px;
        border-radius: 8px;
        border: 1px solid var(--line);
        background: rgba(255, 253, 247, 0.96);
        box-shadow: 0 14px 34px rgba(31, 63, 41, 0.10);
        min-height: 100%;
        border-top: 4px solid var(--leaf-2);
    }

    .advisory-card h3 {
        margin: 0 0 0.85rem 0;
        color: var(--leaf);
        font-family: Georgia, "Times New Roman", serif;
        font-size: 1.45rem;
    }

    .advisory-card p,
    .advisory-card li {
        color: #1a1a1a !important;
        font-size: 1rem;
        line-height: 1.6;
    }

    .advisory-metric {
        margin: 0.8rem 0;
        padding: 0.85rem 1rem;
        border-radius: 8px;
        background: rgba(63, 123, 85, 0.08);
        border: 1px solid rgba(63, 123, 85, 0.12);
        color: var(--leaf);
        font-weight: 700;
    }

    .stButton > button {
        width: 100%;
        min-height: 3.45rem;
        border: none !important;
        border-radius: 8px !important;
        background: linear-gradient(135deg, var(--leaf), var(--leaf-2) 62%, var(--field)) !important;
        color: #fffdf8 !important;
        font-weight: 800 !important;
        font-size: 1rem !important;
        letter-spacing: 0;
        box-shadow: 0 14px 28px rgba(31, 63, 41, 0.23);
        transition: transform 0.22s ease, box-shadow 0.22s ease, filter 0.22s ease !important;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        filter: saturate(1.06);
        box-shadow: 0 22px 38px rgba(31, 63, 41, 0.3);
    }

    .stButton > button:focus:not(:active) {
        border: none !important;
        box-shadow: 0 0 0 4px rgba(201, 151, 51, 0.18), 0 18px 34px rgba(31, 63, 41, 0.24) !important;
    }

    label,
    .stMarkdown p,
    .stCaption {
        color: #1a1a1a;
    }

    .stSlider label,
    .stNumberInput label,
    .stTextInput label,
    .stSelectbox label,
    .stFileUploader label,
    div[data-testid="stWidgetLabel"] label,
    div[data-testid="stWidgetLabel"] p {
        color: #1a1a1a !important;
        font-family: "Times New Roman", Times, serif !important;
        font-weight: 700 !important;
        letter-spacing: 0 !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="base-input"] > div,
    div[data-baseweb="textarea"] > div,
    div[data-baseweb="select"] > div {
        background: rgba(255, 253, 247, 0.96);
        border: 1px solid var(--line);
        border-radius: 8px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
        transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
    }

    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="base-input"] > div:focus-within,
    div[data-baseweb="textarea"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within {
        border-color: rgba(201, 151, 51, 0.7);
        box-shadow: 0 0 0 4px rgba(201, 151, 51, 0.18);
        background: #fffdf8;
    }

    div[data-baseweb="input"] input,
    div[data-baseweb="base-input"] input,
    div[data-baseweb="textarea"] textarea,
    div[data-baseweb="select"] input,
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div {
        color: #183126;
        font-weight: 600;
    }

    div[data-baseweb="select"] * {
        color: #183126 !important;
    }

    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    ul[role="listbox"],
    div[role="listbox"] {
        background: #fffdf8 !important;
        color: #183126 !important;
        border: 1px solid rgba(36, 83, 58, 0.18) !important;
        border-radius: 8px !important;
        box-shadow: 0 18px 42px rgba(24, 50, 33, 0.18) !important;
    }

    ul[role="listbox"] li,
    div[role="option"],
    li[role="option"] {
        background: #fffdf8 !important;
        color: #183126 !important;
        font-weight: 700 !important;
    }

    ul[role="listbox"] li:hover,
    div[role="option"]:hover,
    li[role="option"]:hover,
    div[role="option"][aria-selected="true"],
    li[role="option"][aria-selected="true"] {
        background: rgba(63, 123, 85, 0.14) !important;
        color: #fffdf8 !important;
    }

    ul[role="listbox"] li:hover *,
    div[role="option"]:hover *,
    li[role="option"]:hover *,
    div[role="option"][aria-selected="true"] *,
    li[role="option"][aria-selected="true"] * {
        color: #fffdf8 !important;
    }

    ul[role="listbox"] *,
    div[role="option"] *,
    li[role="option"] * {
        color: #183126 !important;
    }

    div[data-testid="stNumberInput"] button {
        border-radius: 8px !important;
    }

    div[data-testid="stFileUploader"] label,
    div[data-testid="stFileUploader"] label p,
    div[data-testid="stFileUploader"] section,
    div[data-testid="stFileUploader"] section *,
    div[data-testid="stFileUploader"] small,
    div[data-testid="stFileUploader"] span {
        color: #fffdf8 !important;
    }

    div[data-testid="stFileUploader"] section {
        background: linear-gradient(135deg, rgba(36, 83, 58, 0.96), rgba(63, 123, 85, 0.94)) !important;
        border: 1px dashed rgba(255, 253, 248, 0.72) !important;
        border-radius: 8px !important;
    }

    div[data-testid="stFileUploader"] button {
        background: rgba(255, 253, 248, 0.14) !important;
        border: 1px solid rgba(255, 253, 248, 0.58) !important;
        color: #fffdf8 !important;
        border-radius: 8px !important;
    }

    div[data-testid="stFileUploader"] button * {
        color: #fffdf8 !important;
    }

    div[data-baseweb="slider"] [role="slider"] {
        background: var(--leaf) !important;
        border: 3px solid #fffdf8 !important;
        box-shadow: 0 8px 18px rgba(31, 63, 41, 0.24);
    }

    div[data-testid="stSlider"] {
        padding: 0.45rem 0.2rem 0.2rem;
        border-radius: 18px;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        border-bottom: 1px solid var(--line);
        padding-bottom: 0.4rem;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        background: rgba(63, 123, 85, 0.1);
        padding: 0.7rem 1.15rem;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, var(--leaf), var(--field)) !important;
        color: #fffdf8 !important;
    }

    .stMarkdown hr {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(34, 76, 48, 0.22), transparent);
        margin: 2.2rem 0 1rem;
    }

    div[data-testid="stCaptionContainer"] {
        text-align: center;
        color: #687466;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        font-size: 0.82rem;
    }

    section[data-testid="stSidebar"] {
        background:
            linear-gradient(180deg, rgba(18, 48, 32, 0.97) 0%, rgba(31, 81, 50, 0.97) 56%, rgba(58, 104, 62, 0.97) 100%),
            url("https://images.unsplash.com/photo-1464226184884-fa280b87c399?auto=format&fit=crop&w=900&q=80");
        background-size: cover;
        background-position: center;
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }

    section[data-testid="stSidebar"] > div {
        padding-top: 1rem;
    }

    section[data-testid="stSidebar"] [data-testid="stImage"] img {
        border-radius: 8px;
        background: rgba(255, 255, 255, 0.96);
        box-shadow: 0 14px 24px rgba(0, 0, 0, 0.22);
        margin-bottom: 1rem;
    }

    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown,
    section[data-testid="stSidebar"] .stTextInput label,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #f7f3e7 !important;
    }

    [data-testid="stSidebar"] .stCaption,
    [data-testid="stSidebar"] .stMarkdown p {
        color: #f7f3e7 !important;
    }

    section[data-testid="stSidebar"] div[data-baseweb="input"] > div,
    section[data-testid="stSidebar"] div[data-baseweb="base-input"] > div,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background: #fffdf8;
        border: 1px solid rgba(255, 255, 255, 0.42);
        box-shadow: none;
    }

    section[data-testid="stSidebar"] div[data-baseweb="input"] input,
    section[data-testid="stSidebar"] div[data-baseweb="base-input"] input,
    section[data-testid="stSidebar"] div[data-baseweb="select"] *,
    section[data-testid="stSidebar"] div[data-baseweb="select"] span {
        color: #183126 !important;
    }

    section[data-testid="stSidebar"] [data-testid="metric-container"] {
        background: rgba(255, 255, 255, 0.11);
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
    }

    div[data-testid="stMetric"] {
        background: rgba(255, 253, 247, 0.86);
        border: 1px solid var(--line);
        border-radius: 8px;
        padding: 0.9rem 1rem;
    }

    div[data-testid="stMetric"] *,
    section[data-testid="stSidebar"] [data-testid="metric-container"] * {
        color: black !important;
    }

    div[data-testid="stAlert"] {
        border-radius: 8px;
        border: 1px solid rgba(36, 83, 58, 0.12);
    }

    .login-hero {
        width: min(560px, 100%);
        margin: 2.4rem auto 1rem;
        text-align: center;
    }

    .login-logo {
        width: min(260px, 72vw);
        height: auto;
        margin: 0 auto 1.2rem;
        border-radius: 8px;
        box-shadow: 0 12px 28px rgba(24, 50, 33, 0.14);
    }

    .login-title {
        margin: 0;
        color: var(--leaf) !important;
        font-family: Georgia, "Times New Roman", serif;
        font-size: clamp(2rem, 4vw, 3rem);
        font-weight: 800;
    }

    .login-subtitle {
        margin: 0.65rem auto 1.4rem;
        max-width: 420px;
        color: #4d5e52 !important;
        font-size: 1rem;
        line-height: 1.55;
    }

    div[data-testid="stForm"] {
        padding: 26px 28px 30px;
        border-radius: 8px;
        border: 1px solid rgba(36, 83, 58, 0.16);
        background:
            linear-gradient(135deg, rgba(255, 253, 247, 0.98), rgba(237, 245, 237, 0.96)),
            var(--paper);
        box-shadow: 0 22px 58px rgba(24, 50, 33, 0.17);
    }

    div[data-testid="stForm"] .stButton > button,
    div[data-testid="stForm"] .stButton > button *,
    div[data-testid="stForm"] button[kind="secondary"],
    div[data-testid="stForm"] button[kind="secondary"] *,
    div[data-testid="stFormSubmitButton"] button,
    div[data-testid="stFormSubmitButton"] button *,
    div[data-testid="stFormSubmitButton"] p,
    div[data-testid="stFormSubmitButton"] span {
        color: #fffdf8 !important;
    }

    div[data-testid="stFormSubmitButton"] button {
        background: linear-gradient(135deg, var(--leaf), var(--leaf-2) 62%, var(--field)) !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 800 !important;
    }

    div[data-testid="stForm"] input::placeholder {
        color: #1a1a1a !important;
        opacity: 1 !important;
    }

    div[data-testid="stForm"] div[data-baseweb="base-input"] button,
    div[data-testid="stForm"] div[data-baseweb="base-input"] button *,
    div[data-testid="stForm"] div[data-baseweb="base-input"] svg,
    div[data-testid="stForm"] div[data-baseweb="base-input"] svg * {
        color: #1a1a1a !important;
        fill: #1a1a1a !important;
        stroke: #1a1a1a !important;
    }

    @media (max-width: 900px) {
        .block-container {
            padding-top: 1.4rem;
        }

        .main-header {
            padding: 24px 20px;
            min-height: 260px;
        }

        [data-testid="column"],
        .prediction-box,
        .advisory-card {
            border-radius: 8px;
        }

        .brand-logo {
            width: min(210px, 58vw);
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_login_page():
    st.markdown(
        f"""
        <div class="login-hero">
            <img class="login-logo" src="{logo_data_uri}" alt="AgriSmart logo">
            <h1 class="login-title">AgriSmart</h1>
            <p class="login-subtitle">Sign in to open the Crop Decision Support System.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, login_col, right_col = st.columns([1, 1.15, 1])
    with login_col:
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter any username")
            password = st.text_input("Password", type="password", placeholder="Enter any password")
            submitted = st.form_submit_button("Enter AgriSmart")

        if submitted:
            if username.strip() and password.strip():
                st.session_state.is_logged_in = True
                st.session_state.login_user = username.strip()
                st.rerun()
            else:
                st.error("Type anything in both username and password to enter.")


if not st.session_state.get("is_logged_in", False):
    render_login_page()
    st.stop()

st.markdown(
    f"""
    <div class="main-header">
        <div class="hero-brand-wrap">
            <div class="hero-copy">
                <div class="hero-eyebrow">AgriSmart</div>
                <div class="hero-title">{translate_text("Smart Crop Advisory System", initial_language)}</div>
                <div class="hero-badge-row" aria-hidden="true">
                    <div class="hero-badge">NPK</div>
                    <div class="hero-badge">Weather</div>
                    <div class="hero-badge">Market</div>
                </div>
            </div>
            <img class="brand-logo" src="{logo_data_uri}" alt="AgriSmart logo">
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_model():
    try:
        return joblib.load("model.pkl")
    except Exception:
        return None


class VoiceController:
    def __init__(self):
        self.engine = None
        self.thread = None
        self.is_speaking = False
        self.last_error = None
        self.lock = threading.Lock()

    def playing(self):
        with self.lock:
            thread_is_alive = self.thread is not None and self.thread.is_alive()
            if self.is_speaking and not thread_is_alive:
                self.is_speaking = False
            return self.is_speaking and thread_is_alive

    def stop(self):
        with self.lock:
            engine = self.engine
            self.is_speaking = False
        if engine is not None:
            try:
                engine.stop()
            except Exception:
                pass

    def start(self, text, language):
        if pyttsx3 is None:
            return False, translate_text("pyttsx3 is not installed. Run `pip install pyttsx3` to enable voice output.", language)

        if self.playing():
            self.stop()
            return True, translate_text("Voice output stopped.", language)

        with self.lock:
            self.last_error = None
            self.is_speaking = True
            self.thread = threading.Thread(target=self._speak, args=(text, language), daemon=True)
            self.thread.start()
        return True, translate_text("Voice output started. Click the button again to stop it.", language)

    def _speak(self, text, language):
        try:
            engine = pyttsx3.init()
            with self.lock:
                if not self.is_speaking:
                    engine.stop()
                    return
                self.engine = engine

            self._set_language_voice(engine, language)
            engine.say(text)
            engine.runAndWait()
        except Exception as exc:
            with self.lock:
                self.last_error = str(exc)
        finally:
            with self.lock:
                self.is_speaking = False
                self.engine = None

    def _set_language_voice(self, engine, language):
        language_voice_hints = {
            "Telugu": ["telugu", "te-", "te_", "te "],
            "Hindi": ["hindi", "hi-", "hi_", "hi "],
            "Tamil": ["tamil", "ta-", "ta_", "ta "],
            "Kannada": ["kannada", "kn-", "kn_", "kn "],
        }
        voices = engine.getProperty("voices")
        for voice in voices:
            voice_blob = f"{getattr(voice, 'name', '')} {getattr(voice, 'id', '')}".lower()
            if any(hint in voice_blob for hint in language_voice_hints.get(language, [])):
                engine.setProperty("voice", voice.id)
                break


@st.cache_resource
def get_voice_controller():
    return VoiceController()


def toggle_recommendation_voice(text, language):
    controller = get_voice_controller()
    success, message = controller.start(text, language)
    if controller.last_error:
        return False, f"{translate_text('Voice output failed:', language)} {controller.last_error}"
    return success, message


def render_weather_panel():
    with st.sidebar:
        st.image(str(LOGO_PATH), use_container_width=True)
        if st.button("Logout"):
            st.session_state.is_logged_in = False
            st.session_state.pop("login_user", None)
            st.rerun()
        sidebar_language = st.session_state.get("selected_language", "English")
        st.header(f"🌦️ {translate_text('Weather Panel', sidebar_language)}")
        location = st.text_input(translate_text("City Name:", sidebar_language), "Amaravati")
        api_key = st.text_input(translate_text("OpenWeather API Key:", sidebar_language), type="password")

        if "weather_data" not in st.session_state:
            st.session_state.weather_data = fetch_weather_data(location, api_key)

        if st.button(translate_text("Check Forecast", sidebar_language)):
            st.session_state.weather_data = fetch_weather_data(location, api_key)

        weather_data = st.session_state.weather_data
        if "error" in weather_data:
            st.error(translate_text(weather_data["error"], sidebar_language))
        else:
            st.metric(translate_text("Temperature", sidebar_language), f"{weather_data['temperature']} °C")
            st.metric(translate_text("Humidity", sidebar_language), f"{weather_data['humidity']}%")
            st.info(f"{translate_text('Condition:', sidebar_language)} {translate_text(weather_data['weather'], sidebar_language)}")
            if weather_data.get("mocked"):
                st.caption(translate_text("Showing default demo weather because no API key was provided.", sidebar_language))

        st.markdown("---")
        st.selectbox(translate_text("Language", sidebar_language), LANGUAGES, key="selected_language")
        return location, weather_data


def build_voice_text(result, language):
    return (
        f"{translate_text('Recommended Crop', language)}: {result['display_crop']}. "
        f"{translate_text('Fertilizer Advice', language)}: {result['fertilizer_display']}. "
        f"{translate_text('State Advice', language)}: {result['state_advice']} "
        f"{translate_text('Estimated Market Price', language)}: {result['price_text']}."
    )


def get_crop_visuals(crop_name):
    emoji = CROP_EMOJIS.get(crop_name, "🌱")
    image = CROP_IMAGES.get(crop_name)
    return emoji, image


def get_top_crop_suggestions(model, input_data, predicted_crop):
    if model is not None and hasattr(model, "predict_proba") and hasattr(model, "classes_"):
        probabilities = model.predict_proba(input_data)[0]
        ranked = np.argsort(probabilities)[::-1][:3]
        return [(model.classes_[idx], float(probabilities[idx])) for idx in ranked]

    fallback = [predicted_crop]
    for crop in CROP_EMOJIS:
        if crop != predicted_crop:
            fallback.append(crop)
        if len(fallback) == 3:
            break
    return [(crop, 0.0) for crop in fallback]


def format_price(price_value, language):
    if not price_value:
        return translate_text("Not available", language)
    return f"₹ {price_value} / quintal"


def get_mode_defaults(soil_type):
    return QUICK_MODE_DEFAULTS.get(soil_type, {"n": 60, "p": 45, "k": 50})


rf_model = load_model()
location, weather_data = render_weather_panel()
language = st.session_state.get("selected_language", "English")

if "recommendation_result" not in st.session_state:
    st.session_state.recommendation_result = None

st.info(translate_text("This system supports farmer decisions, not replaces them.", language))
if rf_model is None:
    st.error(translate_text("Model file `model.pkl` is not loaded. Please run the training script before generating prediction.", language))

step1_col, step2_col = st.columns(2, gap="large")
with step1_col:
    st.subheader(translate_text("Step 1: Location + Season", language))
    st.caption(translate_text("Use local climate or weather panel values for better guidance", language))
    state = st.selectbox(translate_text("State", language), STATES)
    season = st.selectbox(translate_text("Season", language), SEASONS)
    land_area = st.number_input(translate_text("Land Area (acres)", language), min_value=0.1, value=1.0, step=0.1)

with step2_col:
    st.subheader(translate_text("Step 2: Soil + NPK", language))
    st.caption(translate_text("Adjust values based on your soil test report", language))
    st.markdown(f"**{translate_text('🌱 Soil Details', language)}**")
    soil_type = st.selectbox(translate_text("Soil Type", language), SOIL_TYPES)
    input_mode = st.selectbox(
        translate_text("Input Mode", language),
        [translate_text("Quick Mode", language), translate_text("Advanced Mode", language)],
    )
    quick_defaults = get_mode_defaults(soil_type)
    is_quick_mode = input_mode == translate_text("Quick Mode", language)
    if is_quick_mode:
        st.caption(translate_text("Quick Mode uses suggested NPK values based on soil type.", language))
    n_val = st.slider(translate_text("Nitrogen (N)", language), 0, 150, quick_defaults["n"] if is_quick_mode else 50, disabled=is_quick_mode)
    p_val = st.slider(translate_text("Phosphorus (P)", language), 0, 150, quick_defaults["p"] if is_quick_mode else 50, disabled=is_quick_mode)
    k_val = st.slider(translate_text("Potassium (K)", language), 0, 150, quick_defaults["k"] if is_quick_mode else 50, disabled=is_quick_mode)

env_col1, env_col2, env_col3 = st.columns(3)
st.markdown(f"**{translate_text('🌤️ Weather Details', language)}**")
with env_col1:
    temp_val = st.number_input(translate_text("Temperature (°C)", language), 0.0, 50.0, 25.0)
with env_col2:
    hum_val = st.number_input(translate_text("Humidity (%)", language), 0.0, 100.0, 70.0)
with env_col3:
    ph_val = st.number_input(translate_text("Soil pH Level", language), 0.0, 14.0, 6.5)

st.subheader(translate_text("Step 3: Generate", language))
st.caption(translate_text("Tip: If unsure, follow the first recommendation.", language))

st.markdown("<br>", unsafe_allow_html=True)

if st.button(translate_text("Get Smart Recommendation", language)):
    if rf_model is None:
        st.error(translate_text("Model file `model.pkl` not found. Please run the training script.", language))
    else:
        with st.spinner(translate_text("Analyzing data...", language)):
            input_data = np.array([[n_val, p_val, k_val, temp_val, hum_val, ph_val]])
            prediction = rf_model.predict(input_data)[0]
            fert_rec = get_fertilizer_recommendation(n_val, p_val, k_val)
            organic_plan = get_organic_farming_plan(prediction, land_area)
            suitability = get_suitability_feedback(prediction, season, soil_type)
            state_advice = get_state_specific_advice(state)
            market_price = get_crop_market_price(prediction)
            disease_options = get_disease_advisory(prediction)
            weather_alerts = get_weather_alerts(weather_data)
            top_suggestions = get_top_crop_suggestions(rf_model, input_data, prediction)
            explain_points = explain_crop_choice(
                prediction, n_val, p_val, k_val, temp_val, hum_val, ph_val, season, soil_type, state
            )

            st.session_state.recommendation_result = {
                "crop": prediction,
                "display_crop": get_crop_display_name(prediction, language),
                "fertilizer": fert_rec,
                "fertilizer_display": translate_text(fert_rec, language),
                "organic_plan": organic_plan,
                "suitability": suitability,
                "state_advice": state_advice,
                "market_price": market_price,
                "price_text": format_price(market_price, language),
                "diseases": disease_options,
                "weather_alerts": weather_alerts,
                "top_suggestions": top_suggestions,
                "explain_points": explain_points,
                "state": state,
                "season": season,
                "soil_type": soil_type,
                "location": location,
            }
        st.success(translate_text("Recommendation generated successfully!", language))

result = st.session_state.recommendation_result

tab1, tab2, tab3 = st.tabs(
    [
        translate_text("Crop Recommendation", language),
        translate_text("Disease Detection", language),
        translate_text("Market Info", language),
    ]
)

with tab1:
    if not result:
        st.info(translate_text("No crop predicted yet.", language))
    else:
        display_crop = get_crop_display_name(result["crop"], language)
        fertilizer_display = translate_text(result["fertilizer"], language)
        price_text = format_price(result["market_price"], language)
        crop_emoji, crop_image = get_crop_visuals(result["crop"])

        summary_col1, summary_col2, summary_col3 = st.columns(3)
        with summary_col1:
            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("Summary", language)}</h3>
                    <p><b>{crop_emoji} {translate_text("Recommended Crop", language)}</b></p>
                    <p>{display_crop}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with summary_col2:
            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("Estimated Market Price", language)}</h3>
                    <p><b>💰 {price_text}</b></p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with summary_col3:
            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("Season Fit", language)}</h3>
                    <p><b>📍 {translate_text(result['suitability']['season_fit'], language)}</b></p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            f"""
            <div class="prediction-box">
                <p style="font-size: 18px;">{translate_text("Recommended Crop", language)}</p>
                <div class="crop-text">{crop_emoji} {display_crop}</div>
                <p style="font-size: 20px;"><b>{translate_text("Fertilizer Advice", language)}:</b> {fertilizer_display}</p>
                <p style="color: #1a1a1a;"><i>{translate_text("This recommendation is based on the trained Random Forest model and simple SIH rule-based advisory layers.", language)}</i></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if crop_image:
            st.image(crop_image, caption=f"{crop_emoji} {display_crop}", use_container_width=True)

        voice_controller = get_voice_controller()
        if voice_controller.playing():
            st.caption(translate_text("Voice is playing. Click the button again to stop it.", language))

        if st.button(f"🔊 {translate_text('Read Recommendation Aloud', language)}"):
            voice_result = dict(result)
            voice_result["display_crop"] = display_crop
            voice_result["fertilizer_display"] = fertilizer_display
            voice_result["price_text"] = price_text
            success, message = toggle_recommendation_voice(build_voice_text(voice_result, language), language)
            if success:
                st.success(message)
            else:
                st.warning(message)

        st.markdown(f"### {translate_text('Top 3 Crop Suggestions', language)}")
        suggestion_cols = st.columns(3)
        for idx, (crop_name, score) in enumerate(result["top_suggestions"]):
            suggestion_display = get_crop_display_name(crop_name, language)
            suggestion_emoji, _ = get_crop_visuals(crop_name)
            label = translate_text("Best Match", language) if idx == 0 else translate_text(f"Alternative {idx}", language)
            with suggestion_cols[idx]:
                confidence_text = (
                    f"{translate_text('Model confidence:', language)} {round(score * 100, 1)}%"
                    if score
                    else translate_text("Rule-based backup suggestion", language)
                )
                st.markdown(
                    f"""
                    <div class="advisory-card">
                        <h3>{label}</h3>
                        <p style="font-size: 1.2rem;"><b>{suggestion_emoji} {suggestion_display}</b></p>
                        <p>{confidence_text}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        advice_col, organic_col = st.columns(2, gap="large")

        with advice_col:
            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("State Advice", language)}</h3>
                    <p><b>{translate_text("Season Fit", language)}:</b> {translate_text(result['suitability']['season_fit'], language)}</p>
                    <p><b>{translate_text("Soil Fit", language)}:</b> {translate_text(result['suitability']['soil_fit'], language)}</p>
                    <p><b>{translate_text("Region:", language)}</b> {result['state']}</p>
                    <p>{translate_text(result['state_advice'], language)}</p>
                    <p><b>{translate_text("Suitability Summary:", language)}</b> {translate_text(result['suitability']['summary'], language)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("Crop Advice for", language)} {display_crop}</h3>
                    <p><b>{translate_text("Watering:", language)}</b> {translate_text(result['organic_plan']['watering'], language)}</p>
                    <p><b>{translate_text("Field Guidance:", language)}</b> {translate_text(result['organic_plan']['crop_advice'], language)}</p>
                    <p><b>{translate_text("Best Organic Components:", language)}</b> {", ".join(result['organic_plan']['booster_components'])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with organic_col:
            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("Organic Farming Plan", language)}</h3>
                    <p>{translate_text("Calculated for", language)} <b>{land_area} {translate_text("acre(s).", language)}</b></p>
                    <div class="advisory-metric">{translate_text("Panchagavya", language)}: {result['organic_plan']['panchagavya_total_litres']} {translate_text("litres", language)}</div>
                    <div class="advisory-metric">{translate_text("Vermicompost", language)}: {result['organic_plan']['vermicompost_total_kg']} {translate_text("kg", language)}</div>
                    <p><b>{translate_text("Panchagavya schedule:", language)}</b> {translate_text(result['organic_plan']['application_schedule']['panchagavya'], language)}</p>
                    <p><b>{translate_text("Vermicompost schedule:", language)}</b> {translate_text(result['organic_plan']['application_schedule']['vermicompost'], language)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{translate_text("Weather Alerts", language)}</h3>
                """,
                unsafe_allow_html=True,
            )
            if result["weather_alerts"]:
                for alert in result["weather_alerts"]:
                    st.warning(translate_text(alert, language))
            else:
                st.success(translate_text("No major weather warning based on the current weather panel values.", language))
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            f"""
            <div class="advisory-card">
                <h3>{translate_text("Why this crop?", language)}</h3>
                <p>{translate_text("This section explains the recommendation using your NPK, temperature, humidity, pH, season, soil, and location inputs.", language)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for point in result["explain_points"]:
            st.write(f"- {translate_text(point, language)}")

with tab2:
    uploaded_file = st.file_uploader(translate_text("Upload a crop leaf image", language), type=["png", "jpg", "jpeg"])
    if uploaded_file is not None:
        st.image(uploaded_file, caption=translate_text("Uploaded crop image", language), use_container_width=True)

    if not result:
        st.info(translate_text("Generate a crop recommendation first to unlock crop-based disease suggestions.", language))
    else:
        st.markdown(
            f"""
            <div class="advisory-card">
                <h3>{translate_text("Possible Diseases", language)} - {get_crop_display_name(result['crop'], language)}</h3>
                <p>{translate_text("Based on your crop, these diseases are most likely.", language)}</p>
                <p>{translate_text("Student-project note: this is rule-based advisory linked to the predicted crop. The image upload is included for the SIH-style workflow.", language)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for disease in result["diseases"]:
            st.markdown(
                f"""
                <div class="advisory-card">
                    <h3>{disease['name']}</h3>
                    <p><b>{translate_text("Remedy", language)}:</b> {disease['remedy']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

with tab3:
    if not result:
        st.info(translate_text("Generate a crop recommendation to view market information.", language))
    else:
        display_crop = get_crop_display_name(result["crop"], language)
        price_text = format_price(result["market_price"], language)
        compare_options = [result["crop"]] + [crop for crop, _ in result["top_suggestions"] if crop != result["crop"]]
        if len(compare_options) < 2:
            compare_options.append("Maize")
        st.markdown(
            f"""
            <div class="advisory-card">
                <h3>{translate_text("Market Info", language)}</h3>
                <p><b>{translate_text("Estimated Market Price", language)}:</b> {price_text}</p>
                <p><b>{translate_text("Recommended Crop", language)}:</b> {display_crop}</p>
                <p><b>{translate_text("Location:", language)}</b> {result['state']} | <b>{translate_text("Season", language)}:</b> {translate_text(result['season'], language)} | <b>{translate_text("Soil Type", language)}:</b> {translate_text(result['soil_type'], language)}</p>
                <p>{translate_text("Use this as an approximate demo value for presentation. Real mandi prices can change by district and date.", language)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        compare_crop = st.selectbox(translate_text("Compare market price with another crop", language), compare_options[1:], key="market_compare_crop")
        compare_crop_price = get_crop_market_price(compare_crop)
        compare_crop_display = get_crop_display_name(compare_crop, language)

        compare_col1, compare_col2 = st.columns(2)
        with compare_col1:
            st.metric(display_crop, price_text)
        with compare_col2:
            st.metric(compare_crop_display, format_price(compare_crop_price, language))

        if result["market_price"] and compare_crop_price:
            higher_crop = display_crop if result["market_price"] >= compare_crop_price else compare_crop_display
            st.success(f"{translate_text('Higher market price:', language)} {higher_crop}")

st.markdown("---")
st.caption(translate_text("This system supports farmer decisions, not replaces them.", language))
