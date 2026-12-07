import streamlit as st
import re
import json
import csv
import base64
from datetime import datetime
from pathlib import Path
from openai import OpenAI

# ============================================================
# 1. SETUP & FULL-PAGE BACKGROUND
# ============================================================
st.set_page_config(page_title="Guardian - Scam Buster", page_icon="🛡️", layout="wide")

BASE_DIR = Path(__file__).parent

def get_base64_of_bin_file(bin_file):
    file_path = BASE_DIR / bin_file
    if file_path.exists():
        return base64.b64encode(file_path.read_bytes()).decode()
    return None

# Load the doodle background
bg_b64 = get_base64_of_bin_file("bg.jpg") or get_base64_of_bin_file("bg.png")

if bg_b64:
    # We add a 75% white overlay so the doodles are visible but the text is readable
    bg_css = f"""
        background-image: linear-gradient(rgba(255, 255, 255, 0.75), rgba(255, 255, 255, 0.75)), 
                          url("data:image/jpeg;base64,{bg_b64}") !important;
        background-size: 350px !important;
        background-repeat: repeat !important;
        background-attachment: fixed !important;
    """
else:
    # Fallback color if the image isn't found
    bg_css = "background-color: #F4F4F9;"

st.markdown(f"""
<style>
    /* Apply background to the entire app */
    .stApp {{
        {bg_css}
    }}

    /* Make sure text is dark and readable */
    h1, h2, h3, p, span, label {{
        color: #1A1A1A !important;
    }}

    /* Style the inputs to look like clean white boxes */
    div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea {{
        background-color: white !important;
        border-radius: 12px !important;
        border: 2px solid #DDD !important;
        color: #111 !important;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }}

    /* WhatsApp Header */
    .wa-header {{
        background-color: #075E54;
        color: white !important;
        padding: 15px;
        border-radius: 15px;
        display: flex;
        align-items: center;
        gap: 12px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.2);
        margin-bottom: 15px;
    }}
    .wa-header b, .wa-header span {{ color: white !important; }}
    .wa-avatar {{
        background-color: #25D366; width: 40px; height: 40px; border-radius: 50%;
        display: flex; justify-content: center; align-items: center;
        font-weight: bold; color: #075E54 !important; font-size: 18px;
    }}

    /* WhatsApp Bubbles */
    .wa-bubble-in {{
        background-color: white; padding: 12px 16px; border-radius: 15px; border-top-left-radius: 0;
        margin: 15px 20px 15px 0; box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        font-family: sans-serif; font-size: 15px; color: #111 !important;
    }}

    /* Verdict Cards */
    .verdict-card {{
        padding: 25px; border-radius: 20px; background: white;
        box-shadow: 0 8px 20px rgba(0,0,0,0.15); margin-bottom: 15px;
        border-top: 5px solid #CCC;
    }}
    .verdict-scam    {{ border-left: 12px solid #FF4444; }}
    .verdict-genuine {{ border-left: 12px solid #00C851; }}
    .verdict-false   {{ border-left: 12px solid #FF8800; }}
    .verdict-cannot  {{ border-left: 12px solid #33B5E5; }}
    .big-verdict {{ font-size: 28px; font-weight: bold; margin-bottom: 12px; }}
</style>
""", unsafe_allow_html=True)

try:
    api_key = st.secrets["CAIMEX_API_KEY"]
    client = OpenAI(base_url="https://api.caimex.ai/v1", api_key=api_key, timeout=10.0, max_retries=0)
except Exception:
    client = None

# ============================================================
# 2. AI LOGIC & RULES (Unchanged)
# ============================================================
TRUSTED_FACTS = """
- Mosi Mobile: Real messages from sender 'MOSI' or '555'. NEVER asks for PIN.
- Msasa Bank: Real messages from 'MSASABANK'. NEVER asks for PIN or card.
- Mobile money: Real messages from 'Mobile money', never a person's number.
- ZIMSEC: Results via SCHOOL. No paid WhatsApp links.
- Kopje City Council: Real notices from 'KOPJE-CC'.
- Jobs/NGOs: NEVER charge a fee to apply.
- Health: Cholera spreads through dirty water. No herbal cure for HIV.
"""

SYSTEM_PROMPT = f"""You are Guardian, a family safety bot in Zimbabwe.
Classify the message into exactly one of: scam, false_information, genuine, cannot_check.
Give a 1-2 sentence reason and one safe next step. Never invent a source. Use ONLY the facts below.
{TRUSTED_FACTS}
Reply EXACTLY:
Verdict: <one of the four>
Reason: <1-2 sentences>
Next Step: <one safe action>
"""

def rule_engine(text, sender):
    t = text.lower()
    s = sender.lower().strip()
    official = s in ["mosi", "msasabank", "kopje-cc", "mobile money"]
    if official:
        if any(k in t for k in ["never ask", "we will never", "usapa", "haambokumbiri", "alert", "warning", "notice", "reminder", "security"]):
            return ("genuine", "Official sender name verified. It asks for nothing sensitive.", "Proceed as normal.")
        if "pin" in t and "never" not in t:
            return ("scam", "Official senders never ask for your PIN.", "Do not reply. Contact the official helpline.")
        if "$" not in t and "send" not in t:
            return ("genuine", "From an official sender name, and asks for nothing.", "No action needed.")
    if "mistake" in t and ("sent you" in t or "sent $" in t) and ("send it back" in t or "send back" in t or "ndokumbirawo" in t):
        return ("scam", "The 'sent by mistake' trick. Real money messages come from 'Mobile money'.", "Do not send money back.")
    if any(k in t for k in ["police station", "in trouble", "friend's phone", "using a friend"]) and "send" in t and "$" in t:
        return ("scam", "Pretends to be family in trouble. Classic emergency scam.", "Call the person on their usual number.")
    if ("don't tell" in t or "dont tell" in t) and "$" in t:
        return ("scam", "Asks you to keep it secret and send money.", "Call the person directly to verify.")
    if ("bank" in t or "msasa" in t) and ("pin" in t or "card number" in t or "blocked" in t):
        return ("scam", "Msasa Bank never asks for your PIN by SMS.", "Do not reply. Call the number on your card.")
    if any(k in t for k in ["free", "won", "prize", "lucky draw", "mubairo"]) and any(k in t for k in ["link", "pin", "fee", "bhadhara", "www.", "http"]):
        return ("scam", "Prizes never require a fee, link click, or PIN.", "Block the sender.")
    if "cholera" in t and any(k in t for k in ["salt", "masts", "mhepo"]):
        return ("false_information", "Cholera spreads through dirty water, not salt water.", "Boil water and wash hands.")
    if "zimsec" in t and "whatsapp" in t:
        return ("false_information", "ZIMSEC results come through schools, not WhatsApp.", "Check with your child's school.")
    hearsay = ["accident", "power cut", "fares", "closed", "mvura", "magetsi", "bread"]
    if any(k in t for k in hearsay) and not any(k in t for k in ["$", "send", "pin", "pay"]):
        return ("cannot_check", "Hearsay with no official source.", "Verify with local authorities.")
    return (None, None, None)

def ask_ai(message, sender):
    resp = client.chat.completions.create(
        model="caimex/auto",
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": f"Sender: {sender}\nMessage: {message}"}],
        temperature=0.1,
    )
    raw = resp.choices[0].message.content
    clean = raw.replace("*", "").replace("_", "")
    v = re.search(r"Verdict[:\s]+(\w+)", clean, re.IGNORECASE)
    r = re.search(r"Reason[:\s]+(.+)", clean, re.IGNORECASE)
    s = re.search(r"Next Step[:\s]+(.+)", clean, re.IGNORECASE)
    return (v.group(1).lower() if v else "cannot_check", r.group(1).strip() if r else "AI could not determine.", s.group(1).strip() if s else "Verify manually.")

def analyse(message, sender, offline=False):
    verdict, reason, step = rule_engine(message, sender)
    if verdict: return verdict, reason, step, "rules"
    if offline or client is None: return "cannot_check", "Offline mode.", "Verify manually.", "fallback"
    try:
        v, r, s = ask_ai(message, sender)
        return v, r, s, "ai"
    except: return "cannot_check", "AI unavailable.", "Verify manually.", "fallback"

# ============================================================
# 3. UI LAYOUT
# ============================================================
st.title("🛡️ Guardian: Family Scam Buster")
st.caption("Fast, offline-first WhatsApp message verification for families.")

with st.sidebar:
    st.header("⚙️ Demo Controls")
    force_offline = st.toggle("🔌 Simulate weak signal", value=False)
    st.divider()
    st.header("⚡ Quick Demo Tests")
    
    if st.button("🚨 Genuine (SIM swap)", use_container_width=True):
        st.session_state.sender = "MOSI"
        st.session_state.message = "MOSI: Pane akumbira SIM swap yenhamba yako nhasi. Kana usiri iwe, enda kuchitoro cheMosi Mobile neID yako. Usapa munhu PIN yako."
        st.rerun()
    if st.button("💀 Fake Bank PIN Theft", use_container_width=True):
        st.session_state.sender = "+263 705 522 404"
        st.session_state.message = "Msasa Bank: Your account will be BLOCKED today. Reply with your card number and PIN."
        st.rerun()

if "sender" not in st.session_state: st.session_state.sender = ""
if "message" not in st.session_state: st.session_state.message = ""

col1, col2 = st.columns([1, 1.2], gap="large")

with col1:
    # WhatsApp Header (Using the HTML class we defined above)
    display_sender = st.session_state.sender if st.session_state.sender else "Unknown Contact"
    avatar_letter = display_sender[0].upper() if display_sender[0].isalpha() else "?"
    
    st.markdown(f'''
    <div class="wa-header">
        <div class="wa-avatar">{avatar_letter}</div>
        <div><b>{display_sender}</b><br><span style="font-size:12px; opacity:0.8;">online</span></div>
    </div>
    <div style="background:#FFF5C4; color:#54656F; font-size:12px; text-align:center; padding:6px; border-radius:8px; margin-bottom:15px;">
        🔒 Messages are end-to-end encrypted.
    </div>
    ''', unsafe_allow_html=True)

    sender_input = st.text_input("Sender Name", value=st.session_state.sender, placeholder="Sender Name or Number")
    message_input = st.text_area("Message", value=st.session_state.message, height=100, placeholder="Paste suspicious message here...")

    # Live Preview Bubble
    if message_input.strip():
        safe_msg = message_input.replace('\n', '<br>')
        st.markdown(f'<div class="wa-bubble-in"><b>{sender_input if sender_input else "Unknown"}</b><br>{safe_msg}<div style="text-align:right; font-size:10px; color:#999; margin-top:5px;">{datetime.now().strftime("%H:%M")} ✓✓</div></div>', unsafe_allow_html=True)

    st.write("")
    analyze_btn = st.button("🔍 Ask Guardian to Analyze", type="primary", use_container_width=True)

with col2:
    st.subheader("🛡️ Guardian's Verdict")
    if analyze_btn:
        if not message_input.strip():
            st.warning("Please paste a message first.")
        else:
            with st.spinner("Checking..."):
                verdict, reason, step, engine = analyse(message_input, sender_input, force_offline)
                
            v = verdict.lower()
            if "scam" in v: css, icon = "verdict-scam", "🚨"
            elif "genuine" in v: css, icon = "verdict-genuine", "✅"
            elif "false" in v: css, icon = "verdict-false", "⚠️"
            else: css, icon = "verdict-cannot", "❓"

            st.markdown(f'<div class="verdict-card {css}"><div class="big-verdict">{icon} {verdict.replace("_", " ").upper()}</div><p><b>Reason:</b> {reason}</p><p><b>Safe next step:</b> {step}</p></div>', unsafe_allow_html=True)
