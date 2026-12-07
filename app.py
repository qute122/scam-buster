import streamlit as st
import re
import json
import csv
import base64
from datetime import datetime
from pathlib import Path
from openai import OpenAI

# ============================================================
# 1. SETUP & STYLING 
# ============================================================
st.set_page_config(page_title="Guardian - Scam Buster", page_icon="🛡️", layout="wide")

BASE_DIR = Path(__file__).parent

def get_base64_of_bin_file(bin_file):
    file_path = BASE_DIR / bin_file
    if file_path.exists():
        return base64.b64encode(file_path.read_bytes()).decode()
    return None

bg_b64 = get_base64_of_bin_file("bg.jpg") or get_base64_of_bin_file("bg.png")

# CSS for the phone container and doodle background
if bg_b64:
    bg_style = f"background-image: url('data:image/jpeg;base64,{bg_b64}'); background-size: cover; background-position: center;"
else:
    bg_style = "background-color: #EFEAE2;" # Fallback if image missing

st.markdown(f"""
<style>
    /* Force all widget labels to be dark so they show up */
    label {{ color: #333 !important; font-weight: bold !important; }}

    /* The Phone Container - Drawn directly around the inputs */
    .phone-frame {{
        {bg_style}
        border: 12px solid #222;
        border-radius: 40px;
        padding: 20px;
        max-width: 400px;
        margin: 0 auto;
        box-shadow: 0 20px 40px rgba(0,0,0,0.3);
    }}

    /* WhatsApp Bubbles */
    .wa-bubble-in {{
        background-color: #FFFFFF; padding: 10px 14px; border-radius: 12px; border-top-left-radius: 0;
        margin: 15px 20px 15px 0; box-shadow: 0 1px 2px rgba(0,0,0,0.2);
        font-family: sans-serif; font-size: 14px; color: #111;
    }}
    .wa-bubble-out {{
        background-color: #D9FDD3; padding: 10px 14px; border-radius: 12px; border-top-right-radius: 0;
        margin: 15px 0 15px 20px; box-shadow: 0 1px 2px rgba(0,0,0,0.2);
        font-family: sans-serif; font-size: 14px; color: #111;
    }}

    /* Verdict Cards */
    .verdict-card {{ padding: 20px; border-radius: 15px; background: white; box-shadow: 0 4px 10px rgba(0,0,0,0.1); margin-bottom: 15px; }}
    .verdict-scam    {{ border-left: 10px solid #FF4444; }}
    .verdict-genuine {{ border-left: 10px solid #00C851; }}
    .verdict-false   {{ border-left: 10px solid #FF8800; }}
    .verdict-cannot  {{ border-left: 10px solid #33B5E5; }}
    .big-verdict {{ font-size: 24px; font-weight: bold; margin-bottom: 10px; }}
</style>
""", unsafe_allow_html=True)

try:
    api_key = st.secrets["CAIMEX_API_KEY"]
    client = OpenAI(base_url="https://api.caimex.ai/v1", api_key=api_key, timeout=10.0, max_retries=0)
except Exception:
    client = None

DATA = BASE_DIR / "data"

# ============================================================
# 2. AI LOGIC & RULES (Unchanged)
# ============================================================
TRUSTED_FACTS = """
TRUSTED CONTACTS AND FACTS:
- Mosi Mobile: Real messages from sender 'MOSI' or short code '555'. Bundles only via *555#.
  Mosi NEVER asks for your PIN. Mosi never closes lines for not forwarding messages.
- Msasa Bank: Real messages from sender 'MSASABANK' (exact). NEVER asks for PIN, OTP or card.
- Mobile money: Real "money received" comes from sender 'Mobile money', never a person's number.
- ZIMSEC: Results come through the SCHOOL. No paid WhatsApp links.
- Kopje City Council: Real notices from 'KOPJE-CC'.
- Jobs/NGOs: Real employers NEVER charge a fee to apply. Hope Rural Aid Trust charges no fees.
- Health: Cholera spreads through dirty water and food. NOT salt water or phone masts. No herbal cure for HIV. ARVs keep people healthy.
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
    st.subheader("📱 Incoming WhatsApp")
    
    # We put the HTML phone frame directly inside the layout
    st.markdown('<div class="phone-frame">', unsafe_allow_html=True)
    
    # WhatsApp Header
    display_sender = st.session_state.sender if st.session_state.sender else "Unknown Contact"
    st.markdown(f'<div style="background:#075E54; color:white; padding:10px; border-radius:10px; margin-bottom:15px; display:flex; align-items:center; gap:10px;"><div style="background:#25D366; width:35px; height:35px; border-radius:50%; display:flex; justify-content:center; align-items:center; font-weight:bold; color:#075E54;">{display_sender[0].upper()}</div><div><b>{display_sender}</b><br><span style="font-size:12px;">online</span></div></div>', unsafe_allow_html=True)

    # Inputs
    sender_input = st.text_input("Sender Name", value=st.session_state.sender)
    message_input = st.text_area("Message", value=st.session_state.message, height=100)

    # Live Preview Bubble
    if message_input.strip():
        safe_msg = message_input.replace('\n', '<br>')
        st.markdown(f'<div class="wa-bubble-in"><b>{sender_input if sender_input else "Unknown"}</b><br>{safe_msg}<div style="text-align:right; font-size:10px; color:#999; margin-top:5px;">{datetime.now().strftime("%H:%M")} ✓✓</div></div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True) # Close phone frame
    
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
