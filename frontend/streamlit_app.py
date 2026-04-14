"""
streamlit_app.py  —  Decepticon Hacking Framework
Redesigned home page — terminal brutalist aesthetic, locked dropdown
"""

import streamlit as st
import time, os, sys
from dotenv import load_dotenv
import httpx
from web.core.app_state import get_app_state_manager

httpx._config.DEFAULT_TIMEOUT_CONFIG = httpx.Timeout(connect=30.0, read=600.0, write=30.0, pool=30.0)
load_dotenv()
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from web.core.executor_manager import get_executor_manager, run_async
from web.utils.validation import get_available_providers

executor_manager = get_executor_manager()

PROVIDERS = {
    "gemini": {
        "label": "Google Gemini",
        "models": [
            {"model_name": "gemini-2.5-flash", "display_name": "Gemini 2.5 Flash", "provider": "gemini",
             "tag": "Recommended", "desc": "Fastest reasoning — best for real-time recon & chaining"},
            {"model_name": "gemini-2.0-flash", "display_name": "Gemini 2.0 Flash", "provider": "gemini",
             "tag": "Higher free-tier quota", "desc": "Reliable tool use across all agent hops"},
        ],
        "env_key": "GOOGLE_API_KEY",
        "key_hint": "Starts with AIza — makersuite.google.com/app/apikey",
    },
    "groq": {
        "label": "Groq (Llama)",
        "models": [
            {"model_name": "llama-3.3-70b-versatile", "display_name": "Llama 3.3 70B", "provider": "groq",
             "tag": "Best quality", "desc": "Ultra-fast inference — deep exploitation chains"},
            {"model_name": "llama-3.1-8b-instant", "display_name": "Llama 3.1 8B Instant", "provider": "groq",
             "tag": "Fastest", "desc": "Lightweight — per-agent key rotation, minimal latency"},
        ],
        "env_key": "GROQ_API_KEY_1",
        "key_hint": "Starts with gsk_ — console.groq.com",
    },
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@300;400;500&display=swap');

/* ── Reset & base ────────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

[data-testid="stSidebarNav"],
section[data-testid="stSidebar"]     { display: none !important; }
[data-testid="stHeader"]             { display: none !important; }
footer, #MainMenu                    { display: none !important; }
[data-testid="stDeployButton"]       { display: none !important; }

html, body, .main, [class*="css"]    { background: #030303 !important; }
.main .block-container {
    background: #030303 !important;
    padding: 0 !important;
    max-width: none !important;
}

body {
    font-family: 'Fira Code', 'Courier New', monospace !important;
    color: #e0e0e0;
    cursor: crosshair;
    font-size: 15px !important;
    line-height: 1.6 !important;
}

/* ── Scanline overlay ────────────────────────────────────────────── */
.main::before {
    content: '';
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    background: repeating-linear-gradient(
        0deg,
        transparent,
        transparent 2px,
        rgba(0,0,0,0.07) 2px,
        rgba(0,0,0,0.07) 4px
    );
    pointer-events: none;
    z-index: 9999;
}

/* ── Container ───────────────────────────────────────────────────── */
.dc-wrap {
    # max-width: 1200px;
    # margin: 0 auto;
    # padding: 0 40px 80px;
}

/* ── Status bar ──────────────────────────────────────────────────── */
.dc-statusbar {
    background: #0a0a0a;
    border-bottom: 1px solid #330000;
    padding: 12px 40px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12px;
    letter-spacing: 0.25em;
    color: #888888;
    font-family: 'Fira Code', monospace;
}
.dc-statusbar .live { color: #ff3333; animation: blink 1.4s step-end infinite; }
.dc-statusbar .ok   { color: #33aa33; }

@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }

/* ── ASCII hero ──────────────────────────────────────────────────── */
.dc-hero {
    padding: 60px 0 48px;
    text-align: center;
    border-bottom: 1px solid #222;
    position: relative;
}

.dc-ascii-wrap {
    text-align: center;
    max-width: 100%;
    overflow-x: auto;
    padding: 10px 0;
    margin: 0 auto;
    margin-right: 62px
}

/* Skull block – white, smaller font */
.dc-skull-block {
    display: inline-block;
    text-align: left;
    margin-bottom: 20px;
}
.dc-skull-line {
    font-family: 'Courier New', Courier, monospace !important;
    font-size: 0.5vw;
    line-height: 1.0;
    color: #ffffff;
    white-space: pre;
}

/* Decepticon banner block – red */
.dc-ascii-block {
    display: inline-block;
    text-align: left;
    font-family: 'Courier New', Courier, monospace !important;
    color: #ff3333;
    text-shadow: 0 0 20px rgba(255,0,0,0.4);
}
.dc-ascii-line {
    white-space: pre;
    font-size: 1.2vw;
    line-height: 1.2;
}

/* Responsive ASCII sizes */
@media screen and (max-width: 1200px) {
    .dc-skull-line { font-size: 14px; }
    .dc-ascii-line { font-size: 15px; }
}
@media screen and (max-width: 800px) {
    .dc-skull-line { font-size: 11px; }
    .dc-ascii-line { font-size: 12px; }
}

.dc-version {
    font-size: 12px;
    letter-spacing: 0.4em;
    color: #aa2222;
    margin-top: 18px;
    font-family: 'Fira Code', monospace;
}

.dc-tagline {
    margin-top: 28px;
    font-size: 18px;
    letter-spacing: 0.18em;
    color: #bbbbbb;
    font-family: 'Fira Code', monospace;
}
.dc-tagline em { color: #ff4444; font-style: normal; }

/* ── Pill badges ─────────────────────────────────────────────────── */
.dc-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: center;
    margin-top: 28px;
}
.dc-pill {
    border: 1px solid #660000;
    background: transparent;
    color: #cc3333;
    font-size: 11px;
    letter-spacing: 0.3em;
    padding: 6px 14px;
    border-radius: 2px;
    text-transform: uppercase;
    font-family: 'Fira Code', monospace;
}

/* ── Section ─────────────────────────────────────────────────────── */
.dc-section { padding: 52px 0 0; }

.dc-section-label {
    font-size: 13px;
    letter-spacing: 0.45em;
    color: #cc3333;
    text-transform: uppercase;
    margin-bottom: 28px;
    display: flex;
    align-items: center;
    gap: 16px;
    font-family: 'Fira Code', monospace;
}
.dc-section-label::after {
    content: '';
    flex: 1;
    height: 1px;
    background: linear-gradient(to right, #550000, transparent);
}

/* ── About ───────────────────────────────────────────────────────── */
.dc-about-text {
    font-size: 16px;
    line-height: 1.9;
    color: #aaaaaa;
    max-width: 800px;
    font-family: 'Fira Code', monospace;
}
.dc-about-text strong { color: #ff4444; font-weight: 500; }

/* ── Agent grid ──────────────────────────────────────────────────── */
.dc-agents {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1px;
    background: #1a1a1a;
    border: 1px solid #1a1a1a;
    margin-top: 4px;
}
.dc-agent {
    background: #0a0a0a;
    padding: 30px 20px;
    position: relative;
}
.dc-agent::before {
    content: attr(data-num);
    position: absolute;
    top: 12px; right: 16px;
    font-size: 10px;
    letter-spacing: 0.3em;
    color: #882222;
    font-family: 'Fira Code', monospace;
}
.dc-agent-name {
    font-size: 20px;
    color: #ff4444;
    letter-spacing: 0.08em;
    margin-bottom: 12px;
    font-family: 'Courier New', monospace;
    font-weight: bold;
}
.dc-agent-role {
    font-size: 13px;
    color: #bbbbbb;
    line-height: 1.7;
    font-family: 'Fira Code', monospace;
}

/* ── Cap grid ────────────────────────────────────────────────────── */
.dc-caps {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 1px;
    background: #151515;
    border: 1px solid #151515;
    margin-top: 4px;
}
.dc-cap {
    background: #080808;
    padding: 30px 28px;
}
.dc-cap-title {
    font-size: 16px;
    color: #ff5555;
    letter-spacing: 0.1em;
    margin-bottom: 12px;
    font-family: 'Fira Code', monospace;
}
.dc-cap-body {
    font-size: 14px;
    color: #aaaaaa;
    line-height: 1.8;
    font-family: 'Fira Code', monospace;
}

/* ── Model panel header ─────────────────────────────────────────── */
.dc-launch-header {
    background: #120000;
    border: 1px solid #660000;
    border-bottom: 1px solid #660000;
    padding: 18px 28px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
    letter-spacing: 0.38em;
    color: #ff6666;
    text-transform: uppercase;
    font-family: 'Fira Code', monospace;
    border-radius: 4px 4px 0 0;
    margin-top: 70px;
    margin-bottom: 0;
}
.dc-launch-header::before {
    content: '▶';
    color: #ff3333;
    font-size: 11px;
}

/* Hide the trigger */
.model-panel-trigger {
    display: none;
}

/* Style the container that immediately follows the trigger */
.model-panel-trigger + div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #120000 !important;                /* Same as header background */
    border: 1px solid #660000 !important;
    border-top: none !important;
    border-radius: 0 0 4px 4px !important;
    padding: 32px 28px !important;
    margin-top: 0 !important;
}

/* Remove extra padding from the inner vertical block */
.model-panel-trigger + div[data-testid="stVerticalBlockBorderWrapper"] .stVerticalBlock {
    padding: 0 !important;
    background: transparent !important;
}

/* Ensure the header matches the container background */
.dc-launch-header {
    background: #120000;
    border: 1px solid #660000;
    border-bottom: 1px solid #660000;
    padding: 18px 28px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
    letter-spacing: 0.38em;
    color: #ff6666;
    text-transform: uppercase;
    font-family: 'Fira Code', monospace;
    border-radius: 4px 4px 0 0;
    margin-bottom: 0;
}

/* ── Widget overrides ────────────────────────────────────────────── */
.dc-model-sub {
    font-size: 14px;
    color: #aaaaaa;
    letter-spacing: 0.08em;
    margin-bottom: 20px;
    font-family: 'Fira Code', monospace;
}

div[data-baseweb="select"] > div {
    background: #120000 !important;
    border: 1px solid #880000 !important;
    border-radius: 3px !important;
    cursor: pointer !important;
}
div[data-baseweb="select"] input {
    cursor: pointer !important;
    caret-color: transparent !important;
    user-select: none !important;
    pointer-events: none !important;
}
div[data-baseweb="select"] * {
    background: #120000 !important;
    color: #ff5555 !important;
    font-family: 'Fira Code', monospace !important;
    font-size: 15px !important;
    letter-spacing: 0.05em !important;
}
ul[data-baseweb="menu"] {
    background: #0a0000 !important;
    border: 1px solid #660000 !important;
    border-radius: 3px !important;
}
ul[data-baseweb="menu"] li {
    background: #0a0000 !important;
    color: #ff7777 !important;
    font-family: 'Fira Code', monospace !important;
    font-size: 14px !important;
}
ul[data-baseweb="menu"] li:hover { background: #1a0000 !important; }

.dc-model-desc {
    background: #0e0e0e;
    border: 1px solid #550000;
    border-left: 4px solid #aa2222;
    padding: 16px 20px;
    margin: 16px 0 24px;
    font-size: 14px;
    color: #cccccc;
    line-height: 1.7;
    font-family: 'Fira Code', monospace;
    border-radius: 0 3px 3px 0;
}

.stButton > button {
    background: #140000 !important;
    border: 1px solid #aa2222 !important;
    color: #ff4444 !important;
    font-family: 'Fira Code', monospace !important;
    font-size: 14px !important;
    letter-spacing: 0.28em !important;
    padding: 18px 32px !important;
    border-radius: 3px !important;
    text-transform: uppercase !important;
    width: 100% !important;
    transition: all 0.12s !important;
    box-shadow: 0 0 20px rgba(200,0,0,0.1) !important;
}
.stButton > button:hover {
    background: #220000 !important;
    border-color: #ff3333 !important;
    box-shadow: 0 0 30px rgba(255,0,0,0.25) !important;
}
.stButton > button[kind="primary"] {
    border-color: #ff3333 !important;
    box-shadow: 0 0 24px rgba(255,0,0,0.2) !important;
}

.dc-nokey {
    border: 1px solid #660000;
    background: #0e0000;
    border-radius: 3px;
    padding: 24px 28px;
    font-size: 14px;
    color: #cc5555;
    line-height: 2.0;
    font-family: 'Fira Code', monospace;
}
.dc-nokey .nh {
    color: #ff6666;
    margin-bottom: 14px;
    font-size: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
}

details summary {
    font-size: 11px !important;
    letter-spacing: 0.28em !important;
    color: #aa3333 !important;
    text-transform: uppercase !important;
    font-family: 'Fira Code', monospace !important;
}
details {
    border: 1px solid #550000 !important;
    background: #0a0000 !important;
    padding: 6px 14px !important;
    border-radius: 3px !important;
    margin-top: 12px !important;
}

.dc-footer {
    text-align: center;
    padding: 48px 0 0;
    font-size: 11px;
    color: #666666;
    letter-spacing: 0.15em;
    font-family: 'Fira Code', monospace;
    border-top: 1px solid #222;
    margin-top: 60px;
}
/* Fixed initialization overlay */
.init-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 10000;
    background: #0a0000;
    border-bottom: 2px solid #ff3333;
    padding: 16px 40px;
    display: flex;
    align-items: center;
    gap: 16px;
    font-family: 'Fira Code', monospace;
    color: #ff5555;
    font-size: 16px;
    letter-spacing: 0.2em;
    box-shadow: 0 0 30px rgba(255,0,0,0.3);
    animation: slideDown 0.2s ease-out;
}

@keyframes slideDown {
    from { transform: translateY(-100%); }
    to { transform: translateY(0); }
}

.init-overlay .spinner {
    width: 20px;
    height: 20px;
    border: 2px solid #660000;
    border-top-color: #ff3333;
    border-radius: 50%;
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to { transform: rotate(360deg); }
}

.init-overlay.success {
    border-bottom-color: #33aa33;
    color: #33aa33;
}

.init-overlay.error {
    border-bottom-color: #ff0000;
    color: #ff0000;
}

.st-emotion-cache-zy6yx3 {
    width: 100%;
    padding: 0rem 4rem 10rem 4rem;
    max-width: initial;
    min-width: auto;
}
.stSpinner > div { color: #ff4444 !important; border-top-color: #ff4444 !important; }
</style>
"""

SKULL_ASCII = r"""
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⡠⢤⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⡴⠟⠃⠀⠀⠙⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⠋⠀⠀⠀⠀⠀⠀⠘⣆⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠾⢛⠒⠀⠀⠀⠀⠀⠀⠀⢸⡆⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣿⣶⣄⡈⠓⢄⠠⡀⠀⠀⠀⣄⣷⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣿⣷⠀⠈⠱⡄⠑⣌⠆⠀⠀⡜⢻⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⣿⡿⠳⡆⠐⢿⣆⠈⢿⠀⠀⡇⠘⡆⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢿⣿⣷⡇⠀⠀⠈⢆⠈⠆⢸⠀⠀⢣⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⣿⣿⣿⣧⠀⠀⠈⢂⠀⡇⠀⠀⢨⠓⣄⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣸⣿⣿⣿⣦⣤⠖⡏⡸⠀⣀⡴⠋⠀⠈⠢⡀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⣾⠁⣹⣿⣿⣿⣷⣾⠽⠖⠊⢹⣀⠄⠀⠀⠀⠈⢣⡀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡟⣇⣰⢫⢻⢉⠉⠀⣿⡆⠀⠀⡸⡏⠀⠀⠀⠀⠀⠀⢇
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢨⡇⡇⠈⢸⢸⢸⠀⠀⡇⡇⠀⠀⠁⠻⡄⡠⠂⠀⠀⠀⠘
⢤⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⠛⠓⡇⠀⠸⡆⢸⠀⢠⣿⠀⠀⠀⠀⣰⣿⣵⡆⠀⠀⠀⠀
⠈⢻⣷⣦⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⡿⣦⣀⡇⠀⢧⡇⠀⠀⢺⡟⠀⠀⠀⢰⠉⣰⠟⠊⣠⠂⠀⡸
⠀⠀⢻⣿⣿⣷⣦⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⢧⡙⠺⠿⡇⠀⠘⠇⠀⠀⢸⣧⠀⠀⢠⠃⣾⣌⠉⠩⠭⠍⣉⡇
⠀⠀⠀⠻⣿⣿⣿⣿⣿⣦⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⣞⣋⠀⠈⠀⡳⣧⠀⠀⠀⠀⠀⢸⡏⠀⠀⡞⢰⠉⠉⠉⠉⠉⠓⢻⠃
⠀⠀⠀⠀⠹⣿⣿⣿⣿⣿⣿⣷⡄⠀⠀⢀⣀⠠⠤⣤⣤⠤⠞⠓⢠⠈⡆⠀⢣⣸⣾⠆⠀⠀⠀⠀⠀⢀⣀⡼⠁⡿⠈⣉⣉⣒⡒⠢⡼⠀
⠀⠀⠀⠀⠀⠘⣿⣿⣿⣿⣿⣿⣿⣎⣽⣶⣤⡶⢋⣤⠃⣠⡦⢀⡼⢦⣾⡤⠚⣟⣁⣀⣀⣀⣀⠀⣀⣈⣀⣠⣾⣅⠀⠑⠂⠤⠌⣩⡇⠀
⠀⠀⠀⠀⠀⠀⠘⢿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡁⣺⢁⣞⣉⡴⠟⡀⠀⠀⠀⠁⠸⡅⠀⠈⢷⠈⠏⠙⠀⢹⡛⠀⢉⠀⠀⠀⣀⣀⣼⡇⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠈⠻⣿⣿⣿⣿⣿⣿⣿⣿⣽⣿⡟⢡⠖⣡⡴⠂⣀⣀⣀⣰⣁⣀⣀⣸⠀⠀⠀⠀⠈⠁⠀⠀⠈⠀⣠⠜⠋⣠⠁⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠙⢿⣿⣿⣿⡟⢿⣿⣿⣷⡟⢋⣥⣖⣉⠀⠈⢁⡀⠤⠚⠿⣷⡦⢀⣠⣀⠢⣄⣀⡠⠔⠋⠁⠀⣼⠃⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠻⣿⣿⡄⠈⠻⣿⣿⢿⣛⣩⠤⠒⠉⠁⠀⠀⠀⠀⠀⠉⠒⢤⡀⠉⠁⠀⠀⠀⠀⠀⢀⡿⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠙⢿⣤⣤⠴⠟⠋⠉⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠑⠤⠀⠀⠀⠀⠀⢩⠇⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
"""

# ASCII banner using exact characters provided.
ASCII_BANNER = """\
██████╗ ███████╗ ██████╗███████╗██████╗ ████████╗██╗ ██████╗ ██████╗ ███╗   ██╗
██╔══██╗██╔════╝██╔════╝██╔════╝██╔══██╗╚══██╔══╝██║██╔════╝██╔═══██╗████╗  ██║
██║  ██║█████╗  ██║     █████╗  ██████╔╝   ██║   ██║██║     ██║   ██║██╔██╗ ██║
██║  ██║██╔══╝  ██║     ██╔══╝  ██╔═══╝    ██║   ██║██║     ██║   ██║██║╚██╗██║
██████╔╝███████╗╚██████╗███████╗██║        ██║   ██║╚██████╗╚██████╔╝██║ ╚████║
╚═════╝ ╚══════╝ ╚═════╝╚══════╝╚═╝        ╚═╝   ╚═╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═══╝"""


def main():
    st.set_page_config(
        page_title="Decepticon",
        page_icon="💀",
        layout="wide",
        initial_sidebar_state="collapsed"
    )
    st.markdown(CSS, unsafe_allow_html=True)

    if st.session_state.get("current_model") and st.session_state.get("executor_ready"):
        st.switch_page("pages/01_Chat.py")
        return
    if st.session_state.get("initialization_in_progress"):
        _handle_initialization()
        return
    if st.session_state.get("current_model") and not st.session_state.get("executor_ready"):
        st.session_state.initialization_in_progress = True
        st.rerun()
        return

    _display_home()


def _display_home():
    available = get_available_providers()
    all_labels, all_models = [], []
    for pk, info in PROVIDERS.items():
        if pk in available:
            for m in info["models"]:
                all_labels.append(f"{info['label']}  ·  {m['display_name']}  [{m['tag']}]")
                all_models.append(m)

    # ── Status bar ─────────────────────────────────────────────────────────────
    st.markdown(f"""
<div class="dc-statusbar">
  <span>DECEPTICON // AUTONOMOUS RED TEAM FRAMEWORK</span>
  <span><span class="live">● LIVE</span> &nbsp;&nbsp;|&nbsp;&nbsp; AGENTS: <span class="ok">STANDBY</span> &nbsp;&nbsp;|&nbsp;&nbsp; v1.0.0</span>
</div>""", unsafe_allow_html=True)

    st.markdown('<div class="dc-wrap">', unsafe_allow_html=True)

    skull_lines = SKULL_ASCII.strip('\n').split('\n')
    skull_html = ''.join(f'<div class="dc-skull-line">{line}</div>' for line in skull_lines)

    # Decepticon banner lines
    ascii_lines = ASCII_BANNER.split('\n')
    ascii_html = ''.join(f'<div class="dc-ascii-line">{line}</div>' for line in ascii_lines)

    # ── Hero ───────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="dc-hero">
    <div class="dc-ascii-wrap">
        <div class="dc-skull-block">{skull_html}</div>
        <div class="dc-ascii-block">{ascii_html}</div>
    </div>
    <div class="dc-version">[ CLASSIFIED · AUTHORIZED USE ONLY · v1.0.0 ]</div>
    <div class="dc-tagline">Autonomous <em>Multi-Agent</em> Hacking Framework</div>
    <div class="dc-pills">
        <span class="dc-pill">Live Shell</span>
        <span class="dc-pill">Multi-Agent</span>
        <span class="dc-pill">Session Logs</span>
    </div>
    </div>""", unsafe_allow_html=True)

    # ── About ──────────────────────────────────────────────────────────────────
    st.markdown("""
<div class="dc-section">
  <div class="dc-section-label">// What is Decepticon</div>
  <p class="dc-about-text">
    Decepticon is an <strong>autonomous multi-agent AI hacking framework</strong> built for
    security researchers, red teamers, and ethical hackers. A swarm of specialist agents
    collaborates in real-time — planning, scanning, exploiting, and reporting — all streamed
    live through a single terminal interface. Every tool call, agent hop, and finding is
    persisted for full <strong>replay and export</strong>.
  </p>
</div>""", unsafe_allow_html=True)

    # ── Agent roster ───────────────────────────────────────────────────────────
    st.markdown("""
<div class="dc-section">
  <div class="dc-section-label">// Agent Roster</div>
  <div class="dc-agents">
    <div class="dc-agent" data-num="AGENT·01">
      <div class="dc-agent-name">Planner</div>
      <div class="dc-agent-role">Orchestrates the swarm. Decomposes objectives into targeted subtasks and coordinates all handoffs.</div>
    </div>
    <div class="dc-agent" data-num="AGENT·02">
      <div class="dc-agent-name">Recon</div>
      <div class="dc-agent-role">OSINT and attack-surface mapping. Enumerates services, versions, and exploitable vectors.</div>
    </div>
    <div class="dc-agent" data-num="AGENT·03">
      <div class="dc-agent-name">Initial Access</div>
      <div class="dc-agent-role">Exploit selection and payload execution. Runs Metasploit, Hydra, and custom tooling autonomously.</div>
    </div>
    <div class="dc-agent" data-num="AGENT·04">
      <div class="dc-agent-name">Summary</div>
      <div class="dc-agent-role">Synthesizes all findings into structured, evidence-based attack reports. Export-ready JSON.</div>
    </div>
  </div>
</div>""", unsafe_allow_html=True)

    # ── Capabilities ───────────────────────────────────────────────────────────
    st.markdown("""
<div class="dc-section">
  <div class="dc-section-label">// Capabilities</div>
  <div class="dc-caps">
    <div class="dc-cap">
      <div class="dc-cap-title">▸ Real-time Streaming</div>
      <div class="dc-cap-body">Every agent response and tool call streamed live. Watch the swarm think, decide, and execute in real time.</div>
    </div>
    <div class="dc-cap">
      <div class="dc-cap-title">▸ Live Shell Execution</div>
      <div class="dc-cap-body">Agents call real system commands inside an isolated Kali container. nmap, metasploit, hydra — all live.</div>
    </div>
    <div class="dc-cap">
      <div class="dc-cap-title">▸ Full Session Logging</div>
      <div class="dc-cap-body">Every event persisted to JSON. Browse history, replay any session, export findings — complete audit trail.</div>
    </div>
    <div class="dc-cap">
      <div class="dc-cap-title">▸ Multi-Model Backend</div>
      <div class="dc-cap-body">Gemini or Groq/Llama at launch. Per-agent key rotation built in. Swap models without restarting.</div>
    </div>
  </div>
</div>""", unsafe_allow_html=True)

    # ── Model selector ─────────────────────────────────────────────────────────
        # ── Model selector ─────────────────────────────────────────────────────────
    st.markdown("""
    <div class="dc-launch-header">Select Model &amp; Initialize Agents</div>
    """, unsafe_allow_html=True)

    # Inject a custom class into the next container using a hidden div + CSS
    st.markdown('<div class="model-panel-trigger"></div>', unsafe_allow_html=True)

    with st.container():
        if not available:
            st.markdown("""
            <div class="dc-nokey">
              <div class="nh">⚠ No API keys detected</div>
              Add at least one provider to your <code>.env</code> file:<br><br>
              <code>GOOGLE_API_KEY=AIza...</code><br><br>
              — or —<br><br>
              <code>GROQ_API_KEY_1=gsk_...</code><br>
              <code>GROQ_API_KEY_2=gsk_...</code><br>
              <code>GROQ_API_KEY_3=gsk_...</code><br>
              <code>GROQ_API_KEY_4=gsk_...</code>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("REFRESH KEYS", use_container_width=True):
                load_dotenv(override=True)
                st.rerun()
        else:
            st.markdown('<div class="dc-model-sub">Choose the AI backend that powers the agent swarm</div>',
                        unsafe_allow_html=True)

            selected_idx = st.selectbox(
                "model",
                options=range(len(all_labels)),
                format_func=lambda i: all_labels[i],
                label_visibility="collapsed",
                key="model_idx",
            )
            chosen = all_models[selected_idx]

            st.markdown(
                f'<div class="dc-model-desc">▸ {chosen["desc"]}</div>',
                unsafe_allow_html=True,
            )

            if st.button("[ INITIALIZE AGENTS  →  LAUNCH ]", use_container_width=True, type="primary"):
                _select_model(chosen)

            missing = [p for p in PROVIDERS if p not in available]
            if missing:
                with st.expander("ADD MORE PROVIDERS"):
                    for p in missing:
                        info = PROVIDERS[p]
                        st.caption(f"{info['label']}: {info['key_hint']}")

    # ── Footer ─────────────────────────────────────────────────────────────────
    st.markdown("""
<div class="dc-footer">
  ⚠ For authorized security testing only. Unauthorized use is illegal. You are responsible for your actions.
</div>""", unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)


def _select_model(model_info: dict):
    get_app_state_manager().save_model_selection(model_info)
    st.session_state.initialization_in_progress = True
    st.rerun()


def _handle_initialization():
    model = st.session_state.get("current_model")
    if not model:
        st.session_state.initialization_in_progress = False
        st.rerun()
        return

    # Create a placeholder at the very top (outside any container)
    # Since Streamlit renders top-down, we need to put this at the beginning of the main block
    # We'll use an empty container and fill it with custom HTML
    status_placeholder = st.empty()
    
    _perform_initialization(model, status_placeholder)


def _perform_initialization(model_info: dict, status_placeholder):
    name = model_info.get("display_name", "Model")
    provider = model_info.get("provider", "")
    
    # Show fixed overlay
    status_placeholder.markdown(f"""
    <div class="init-overlay">
        <div class="spinner"></div>
        <span>INITIALIZING {name.upper()} — ARMING AGENTS...</span>
    </div>
    """, unsafe_allow_html=True)
    
    try:
        success = run_async(executor_manager.initialize_with_model(model_info))
        
        if success:
            # Update to success state
            status_placeholder.markdown(f"""
            <div class="init-overlay success">
                <span>✓ {name.upper()} ONLINE — ALL AGENTS ARMED</span>
            </div>
            """, unsafe_allow_html=True)
            st.session_state.executor_ready = True
            time.sleep(1.5)  # Let user see success message
            st.switch_page("pages/01_Chat.py")
        else:
            # Show error in overlay
            err = st.session_state.get("initialization_error", "Unknown error")
            status_placeholder.markdown(f"""
            <div class="init-overlay error">
                <span>✗ INITIALIZATION FAILED: {err}</span>
            </div>
            """, unsafe_allow_html=True)
            time.sleep(2)
            status_placeholder.empty()  # Clear overlay
            _show_init_error(provider)
    except Exception as e:
        status_placeholder.markdown(f"""
        <div class="init-overlay error">
            <span>✗ INITIALIZATION ERROR: {str(e)}</span>
        </div>
        """, unsafe_allow_html=True)
        time.sleep(2)
        status_placeholder.empty()
        _show_troubleshooting(provider)
        _show_retry_buttons()
    finally:
        st.session_state.initialization_in_progress = False


def _show_init_error(provider: str):
    err = st.session_state.get("initialization_error", "Unknown error")
    st.error(f"INITIALIZATION FAILED: {err}")
    _show_troubleshooting(provider)
    _show_retry_buttons()


def _show_troubleshooting(provider: str):
    if provider == "gemini":
        st.info("Check GOOGLE_API_KEY in .env — must start with AIza — enable billing on GCP")
    elif provider == "groq":
        st.info("Check GROQ_API_KEY_1 through _4 in .env — each must start with gsk_")


def _show_retry_buttons():
    c1, c2 = st.columns(2)
    with c1:
        if st.button("RETRY", use_container_width=True):
            st.rerun()
    with c2:
        if st.button("BACK", use_container_width=True):
            for k in ("current_model", "executor_ready", "initialization_in_progress", "initialization_error"):
                st.session_state[k] = None if k != "executor_ready" else False
            executor_manager.reset()
            st.rerun()


if __name__ == "__main__":
    main()