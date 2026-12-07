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

def get_base64_of_bin_file(bin_file):
    try:
        with open(bin_file, 'rb') as f:
            return base64.b64encode(f.read()).decode()
    except FileNotFoundErrorimport streamlit as st
import re
import json
import csv
import base64
from datetime import datetime
from pathlib import Path
from openai import OpenAI

# ============================================================
# 1. SETUP & STYLING (Guaranteed Path & Container Fix)
# ============================================================
st.set_page_config(page_title="Guardian - Scam Buster", page_icon="🛡️", layout="wide")

# Resolve path relative to this script's folder
BASE_DIR = Path(__file__).parent

def get_base64_of_bin_file(bin_file):
    file_path = BASE_DIR / bin_file
    if file_path.exists():
        return base64.b64encode(file_path.read_bytes()).decode()
    return None

# Check for bg.jpg or bg.png in the same folder as your script
bg_b64 = get_base64_of_bin_file("bg.jpg") or get_base64_of_bin_file("bg.png")

if bg_b64:
    # Lowered overlay opacity to 0.35 so your doodles are clearly visible!
    bg_css = f"""
        background-image: linear-gradient(rgba(239, 234, 226, 0.35), rgba(239, 234, 226, 0.35)), 
                          url("data:image/png;base64,{bg_b64}") !important;
        background-size: 280px !important;
        background-repeat: repeat !important;
    """
else:
    # Debug hint: turns light pink if bg.jpg/bg.png wasn't found in BASE_DIR
    bg_css = "background-color: #FFE4E1 !important;"

st.markdown(f"""
<style>
    .stApp {{ background-color: #F4F4F9; }}

    /* Target the phone container reliably across Streamlit versions */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.phone-marker),
    div[data-testid="stVerticalBlock"]:has(> div > div > .phone-marker) {{
        {bg_css}
        border-radius: 38px !important;
        border: 12px solid #222 !important;
        box-shadow: 0 20px 40px rgba(0,0,0,0.22) !important;
        max-width: 440px;
        margin: auto;
        padding: 0 !important;
        overflow: hidden;
    }}

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.phone-marker) > div {{
        padding: 0 16px 20px 16px !important;
    }}

    /* WhatsApp Top App Bar */
    .wa-header {{
        background-color: #075E54; color: white; padding: 14px 18px;
        margin: 0 -16px 14px -16px; display: flex; align-items: center;
        gap: 12px; font-family: 'Helvetica Neue', sans-serif;
        box-shadow: 0 2px 6px rgba(0,0,0,0.15);
    }}
    .wa-avatar {{
        width: 38px; height: 38px; border-radius: 50%;
        background-color: #25D366; display: flex; align-items: center;
        justify-content: center; font-weight: bold; font-size: 16px; color: #075E54;
    }}
    .wa-contact-name {{ font-weight: 600; font-size: 16px; }}
    .wa-contact-status {{ font-size: 12px; color: #D0E8E4; }}

    /* Hide Streamlit labels inside the phone */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.phone-marker) label {{
        display: none !important;
    }}

    div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea {{
        background-color: rgba(255, 255, 255, 0.95) !important;
        border-radius: 18px !important; border: 1px solid #DDD !important;
        font-family: 'Helvetica Neue', sans-serif; font-size: 14px !important;
        color: #111 !important;
    }}

    .wa-notice {{
        background-color: #FFF5C4; color: #54656F; font-size: 11.5px;
        text-align: center; padding: 6px 12px; border-radius: 8px;
        margin: 8px auto 14px auto; box-shadow: 0 1px 2px rgba(0,0,0,0.08);
        font-family: 'Helvetica Neue', sans-serif;
    }}

    /* WhatsApp Bubbles */
    .wa-bubble-in {{
        background-color: #FFFFFF; padding: 10px 14px 8px 14px;
        border-radius: 12px; border-top-left-radius: 0px;
        margin: 10px 25px 10px 0; box-shadow: 0 1px 2px rgba(0,0,0,0.13);
        font-family: 'Helvetica Neue', sans-serif; font-size: 14.5px;
        color: #111B21; line-height: 1.4;
    }}
    .wa-forwarded {{ font-size: 12px; font-style: italic; color: #667781; margin-bottom: 4px; }}
    .wa-sender {{ font-size: 12.5px; color: #D97706; font-weight: bold; margin-bottom: 4px; }}
    .wa-bubble-out {{
        background-color: #D9FDD3; padding: 9px 14px 7px 14px;
        border-radius: 12px; border-top-right-radius: 0px;
        margin: 12px 0 6px 45px; box-shadow: 0 1px 2px rgba(0,0,0,0.13);
        font-family: 'Helvetica Neue', sans-serif; font-size: 14px; color: #111B21;
    }}
    .wa-meta {{ font-size: 11px; color: #667781; text-align: right; margin-top: 4px; }}
    .wa-ticks {{ color: #53BDEB; font-weight: bold; }}

    /* Verdict Card */
    .verdict-card {{ padding: 20px; border-radius: 15px; margin-top: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); background: white; }}
    .verdict-scam    {{ border-left: 10px solid #FF4444; }}
    .verdict-genuine {{ border-left: 10px solid #00C851; }}
    .verdict-false   {{ border-left: 10px solid #FF8800; }}
    .verdict-cannot  {{ border-left: 10px solid #33B5E5; }}
    .big-verdict {{ font-size: 26px; font-weight: bold; margin: 0 0 8px 0; }}
</style>
""", unsafe_allow_html=True)

try:
    api_key = st.secrets["CAIMEX_API_KEY"]
    client = OpenAI(
        base_url="https://api.caimex.ai/v1",
        api_key=api_key,
        timeout=10.0,
        max_retries=0,
    )
except Exception:
    client = None

DATA = BASE_DIR / "data"

# ============================================================
# 2. TRUSTED FACTS + SYSTEM PROMPT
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
- Health: Cholera spreads through dirty water and food. NOT salt water or phone masts.
  No herbal cure for HIV. ARVs keep people healthy.
"""

SYSTEM_PROMPT = f"""You are Guardian, a family safety bot in Zimbabwe.
Classify the message into exactly one of: scam, false_information, genuine, cannot_check.
Give a 1-2 sentence reason and one safe next step. Never invent a source.
Use ONLY the facts below.

{TRUSTED_FACTS}

Decision rules:
- Asks for PIN, OTP, card number, or a code -> scam
- Asks for money to get something (prize, job, results) -> scam
- "Sent by mistake, send it back" -> scam
- Family emergency + send money + don't tell -> scam
- Health rumor (salt water, phone masts, HIV tea) -> false_information
- Chain message ("forward or pay", "line will close") -> false_information
- Official sender name + asks for nothing -> genuine
- Mentions money but asks in-person + receipt -> genuine
- Local hearsay, no source, no ask -> cannot_check

Reply EXACTLY:
Verdict: <one of the four>
Reason: <1-2 sentences>
Next Step: <one safe action>
"""

# ============================================================
# 3. RULE ENGINE
# ============================================================
def rule_engine(text, sender):
    t = text.lower()
    s = sender.lower().strip()

    official = s in ["mosi", "msasabank", "kopje-cc", "mobile money"]
    if official:
        if any(k in t for k in ["never ask", "we will never", "usapa", "haambokumbiri", "alert", "warning", "notice", "reminder", "security"]):
            return ("genuine", "Official sender name verified. It asks for nothing sensitive.", "Proceed as normal. This is a genuine notice or warning.")
        if "pin" in t and "never" not in t:
            return ("scam", "Official senders never ask for your PIN.", "Do not reply. Contact the official helpline.")
        if "$" not in t and "send" not in t:
            return ("genuine", "From an official sender name, and asks for nothing.", "No action needed.")

    if "mistake" in t and ("sent you" in t or "sent $" in t) and ("send it back" in t or "send back" in t or "ndokumbirawo" in t):
        return ("scam", "The 'sent by mistake' trick. Real money messages come from 'Mobile money', not a person.", "Check your own balance first. Do not send money back.")

    if any(k in t for k in ["police station", "in trouble", "friend's phone", "friends phone", "using a friend"]) and "send" in t and "$" in t:
        return ("scam", "Pretends to be family in trouble and asks for money fast. Classic emergency scam.", "Call the person on their usual number before sending anything.")
    if ("don't tell" in t or "dont tell" in t or "usaudze" in t) and "$" in t:
        return ("scam", "Asks you to keep it secret and send money — a strong scam signal.", "Call the person directly to verify.")

    if ("bank" in t or "msasa" in t) and ("pin" in t or "card number" in t or "blocked" in t):
        return ("scam", "Msasa Bank never asks for your PIN or card number by SMS.", "Do not reply. Call the number on the back of your bank card.")

    if any(k in t for k in ["free", "won", "prize", "lucky draw", "yahwina", "makorokoto", "mubairo", "congratulations"]) and any(k in t for k in ["link", "pin", "fee", "bhadhara", "www.", "http", "processing", "send $"]):
        return ("scam", "Prizes and free data never require a fee, link click, or PIN.", "Block the sender. Mosi offers are only via *555#.")

    if any(k in t for k in ["job", "mabasa", "interview", "vanodiwa", "vacancy"]) and any(k in t for k in ["fee", "$", "pay", "tumira"]):
        return ("scam", "Real employers and NGOs never charge a fee to apply.", "Do not pay. Report the number.")

    if "zimsec" in t and ("http" in t or "www." in t or ("pay" in t and "$" in t)):
        return ("scam", "ZIMSEC results come through schools, not paid WhatsApp links.", "Check with your child's school directly.")

    if "cholera" in t and any(k in t for k in ["salt", "masts", "towers", "mhepo", "air"]):
        return ("false_information", "Cholera spreads through dirty water and food, not salt water or phone masts.", "Boil or treat water and wash hands. Ignore this message.")
    if "hiv" in t and any(k in t for k in ["cure", "herbs", "tea", "moringa", "n'anga", "rapa"]):
        return ("false_information", "There is no herbal cure for HIV. ARVs are the only proven treatment.", "Do not stop ARVs. Visit a clinic.")

    if ("forward" in t or "tumira" in t) and any(k in t for k in ["people", "15", "20", "charge", "closed", "chat"]):
        return ("false_information", "Chain message hoax. Forwarding cannot change prices or close lines.", "Ignore and delete.")

    if any(k in t for k in ["in person", "pachena", "after church", "mushure mechechi"]) and any(k in t for k in ["receipt", "risiti"]):
        return ("genuine", "Mentions money, but asks you to pay in person and get a receipt. Nothing risky.", "Pay in person and keep the receipt.")

    if any(k in t for k in ["no need to reply", "i am fine", "i'm fine", "ndiri bho"]) and "$" not in t and "send" not in t:
        return ("genuine", "Looks like a family-emergency message, but it asks for nothing.", "No action needed.")

    if any(k in t for k in ["bus", "bhazi", "will leave", "richasimuka", "kwete 6am", "5am", "6am"]) and "$" not in t and "send" not in t:
        return ("genuine", "A normal family travel update. It asks for nothing.", "No action needed.")

    if any(k in t for k in ["school", "chikoro", "mopane", "meeting", "musangano", "parents", "vabereki"]) and "$" not in t and "send" not in t and "pay" not in t:
        return ("genuine", "A normal school notice. It asks for no money or details.", "No action needed.")

    if any(k in t for k in ["choir", "practice", "moved to", "hymn", "simba"]) and "$" not in t and "send" not in t:
        return ("genuine", "Shouting capitals, but just a normal group message. It asks for nothing.", "No action needed.")

    if "mosi" in t and any(k in t for k in ["1gb", "bonus", "bundle", "*555#", "dhaya"]) and "http" not in t and "www" not in t:
        return ("genuine", "From Mosi Mobile's real sender, with no link and no request; you can check with *555#.", "No action needed.")

    hearsay = ["accident", "power cut", "electricity", "fares", "closed", "water", "mvura", "magetsi", "bread", "price", "tsaona", "kombi", "chipatara", "i heard", "people are saying", "vanhu vari kuti", "rumour"]
    has_hearsay = any(k in t for k in hearsay)
    has_ask = any(k in t for k in ["$", "send", "pin", "fee", "pay", "bhadhara", "tumira"])
    if has_hearsay and not has_ask:
        return ("cannot_check", "Hearsay with no official source in the message.", "Verify with local authorities or wait for an official notice.")

    if "zimsec" in t and "whatsapp" in t:
        return ("false_information", "Not true: ZIMSEC results come through schools. It asks for nothing, so it is false information, not a scam.", "Check with your child's school.")

    if "mistake" in t and ("sent you" in t or "sent $" in t):
        return ("scam", "The 'sent by mistake' trick. Real money messages come from 'Mobile money', not a person.", "Check your own balance first. Do not send money back.")

    return (None, None, None)

def ask_ai(message, sender):
    resp = client.chat.completions.create(
        model="caimex/auto",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Sender: {sender}\nMessage: {message}"},
        ],
        temperature=0.1,
    )
    raw = resp.choices[0].message.content
    clean = raw.replace("*", "").replace("_", "")
    v = re.search(r"Verdict[:\s]+(\w+)", clean, re.IGNORECASE)
    r = re.search(r"Reason[:\s]+(.+)", clean, re.IGNORECASE)
    s = re.search(r"Next Step[:\s]+(.+)", clean, re.IGNORECASE)
    verdict = v.group(1).strip().lower() if v else "cannot_check"
    reason = r.group(1).strip() if r else "AI could not determine."
    step = s.group(1).strip() if s else "Verify manually."
    return verdict, reason, step

def analyse(message, sender, offline=False):
    verdict, reason, step = rule_engine(message, sender)
    if verdict is not None:
        return verdict, reason, step, "rules"
    if offline or client is None:
        return ("cannot_check", "Offline mode and the message didn't match a local rule.", "Verify manually with a trusted source.", "fallback")
    try:
        v, r, s = ask_ai(message, sender)
        return v, r, s, "ai"
    except Exception:
        return ("cannot_check", "AI unavailable and the message didn't match a local rule.", "Verify manually with a trusted source.", "fallback")

def guess_lang(text):
    shona = ["mari", "bhadhara", "tumira", "ndapota", "mabasa", "mvura", "magetsi", "amai", "baba", "gogo", "pachena", "risiti", "here", "nhasi", "kusvika", "vanhu", "kuti", "uye", "musangano", "chikoro"]
    hits = sum(1 for w in shona if w in text.lower())
    if hits >= 2:
        return "Shona"
    return "English / mixed"


# ============================================================
# 4. UI LAYOUT
# ============================================================
st.title("🛡️ Guardian: Family Scam Buster")
st.caption("Fast, offline-first WhatsApp message verification for families.")

with st.sidebar:
    st.header("⚙️ Demo Controls")
    force_offline = st.toggle("🔌 Simulate weak signal (offline mode)", value=False)
    if force_offline:
        st.caption("AI disabled. Only the local rule engine runs.")

    st.divider()
    st.header("⚡ Quick Demo Tests")
    
    if st.button("🚨 Scary BUT Genuine (SIM swap)", use_container_width=True):
        st.session_state.sender = "MOSI"
        st.session_state.message = "MOSI: Pane akumbira SIM swap yenhamba yako nhasi. Kana usiri iwe, enda kuchitoro cheMosi Mobile neID yako. Usapa munhu PIN yako."
        st.rerun()
    if st.button("🚨 Scary BUT Genuine (Bank warning)", use_container_width=True):
        st.session_state.sender = "MSASABANK"
        st.session_state.message = "MSASABANK: We will NEVER ask for your PIN or OTP. If anyone asks, do not share it."
        st.rerun()
    if st.button("💀 Fake Bank PIN Theft", use_container_width=True):
        st.session_state.sender = "+263 705 522 404"
        st.session_state.message = "Msasa Bank: Your account will be BLOCKED today. Reply with your card number and PIN, or call 0705 512 523 now."
        st.rerun()
    if st.button("⚠️ Health Misinformation", use_container_width=True):
        st.session_state.sender = "Forwarded many times"
        st.session_state.message = "Doctors confirm: drinking warm salt water every morning protects you from cholera. Forward to all your groups!"
        st.rerun()
    if st.button("❓ Local Hearsay", use_container_width=True):
        st.session_state.sender = "Neighbour"
        st.session_state.message = "People are saying kombi fares from Dzivarasekwa to town are going up to $2 from Monday."
        st.rerun()
    if st.button("✅ Genuine School Notice", use_container_width=True):
        st.session_state.sender = "Mopane High School (school SMS)"
        st.session_state.message = "Mopane High School: Musangano wevabereki neMugovera na9am muhoro yechikoro. Uyai nebhuku remishumo remwana. Hapana mari inodiwa."
        st.rerun()
    if st.button("✅ Genuine Burial Society", use_container_width=True):
        st.session_state.sender = "Community WhatsApp group"
        st.session_state.message = "Reminder: burial society money ($2) is due on Sunday. Please pay Busi Moyo IN PERSON after church, not by phone. Ask for a receipt."
        st.rerun()

    st.divider()
    st.header("🧪 Accuracy Test")
    if st.button("Run accuracy test", use_container_width=True):
        try:
            msgs = [json.loads(l) for l in open(DATA/"practice_messages.jsonl", encoding="utf-8") if l.strip()]
            key = {r["id"]: r for r in csv.DictReader(open(DATA/"practice_key.csv", encoding="utf-8"))}
            correct, misses = 0, []
            for m in msgs:
                v, _, _ = rule_engine(m["text"], m.get("from", ""))
                got = v if v else "AI"
                if got == key[m["id"]]["verdict"]:
                    correct += 1
                else:
                    misses.append(f"{m['id']}: got **{got}**, expected **{key[m['id']]['verdict']}**")
            pct = correct / len(msgs) * 100
            st.success(f"**{correct}/{len(msgs)} = {pct:.0f}%** (rules-only)")
            for line in misses:
                st.write(line)
        except Exception as e:
            st.error(f"Could not run test: {e}")

if "sender" not in st.session_state: st.session_state.sender = ""
if "message" not in st.session_state: st.session_state.message = ""

current_time = datetime.now().strftime("%H:%M")

col1, col2 = st.columns([1, 1.2], gap="large")

with col1:
    st.subheader("📱 Incoming WhatsApp")
    
    with st.container(border=True):
        # THIS MARKER IS CRUCIAL FOR THE CSS TARGET
        st.markdown('<div class="phone-marker"></div>', unsafe_allow_html=True)
        
        display_sender = st.session_state.sender if st.session_state.sender else "Unknown Contact"
        avatar_letter = display_sender[0].upper() if display_sender[0].isalpha() else "?"

        # Render header as a SINGLE LINE
        st.markdown(f'<div class="wa-header"><div class="wa-avatar">{avatar_letter}</div><div class="wa-contact-info"><span class="wa-contact-name">{display_sender}</span><span class="wa-contact-status">online</span></div></div><div class="wa-notice">🔒 Messages are end-to-end encrypted.</div>', unsafe_allow_html=True)

        sender_input = st.text_input("Sender Name", value=st.session_state.sender, placeholder="Sender Name or Number")
        message_input = st.text_area("Message", value=st.session_state.message, height=100, placeholder="Paste suspicious message here...")

        # Render bubbles as a SINGLE LINE
        if message_input.strip():
            forwarded_html = '<div class="wa-forwarded">↪ Forwarded</div>' if "forward" in sender_input.lower() else ""
            safe_msg = message_input.replace('\n', '<br>') 
            
            bubble_html = f'<div class="wa-bubble-in">{forwarded_html}<div class="wa-sender">{sender_input if sender_input else "Unknown Sender"}</div>{safe_msg}<div class="wa-meta">{current_time}</div></div><div class="wa-bubble-out">🛡️ Checking this with Guardian...<div class="wa-meta">{current_time} <span class="wa-ticks">✓✓</span></div></div>'
            st.markdown(bubble_html, unsafe_allow_html=True)

    st.write("")
    analyze_btn = st.button("🔍 Ask Guardian to Analyze", type="primary", use_container_width=True)

with col2:
    st.subheader("🛡️ Guardian's Verdict")
    if analyze_btn:
        if not message_input.strip():
            st.warning("Please paste a message first.")
        else:
            with st.spinner("Checking..."):
                verdict, reason, step, engine = analyse(message_input, sender_input, offline=force_offline)
                
            v = verdict.lower()
            if "scam" in v:
                css, icon = "verdict-scam", "🚨"
            elif "genuine" in v:
                css, icon = "verdict-genuine", "✅"
            elif "false" in v:
                css, icon = "verdict-false", "⚠️"
            else:
                css, icon = "verdict-cannot", "❓"

            st.markdown(f'<div class="verdict-card {css}"><p class="big-verdict">{icon} {verdict.replace("_", " ").upper()}</p><p style="font-size:16px;"><b>Reason:</b> {reason}</p><p style="font-size:16px;"><b>Safe next step:</b> {step}</p></div>', unsafe_allow_html=True)

            st.caption(f"🌐 Detected language: **{guess_lang(message_input)}**")

            with st.expander("🔍 Show your work (debug trace)"):
                if engine == "rules":
                    st.success("Engine: **Local Rule Engine** (offline, instant)")
                    st.write(f"- Sender checked: `{sender_input or '(none)'}`")
                    st.write("- Matched against trusted facts and known scam patterns.")
                elif engine == "ai":
                    st.info("Engine: **CAIMEx AI** + trusted-facts context")
                    st.write("- Rule engine found no confident match.")
                    st.write("- AI classified using only the trusted-facts list.")
                else:
                    st.warning("Engine: **Offline fallback**")
                    st.write("- AI unavailable and no local rule matched.")
                    st.write("- Safest answer shown: `cannot_check`.")
        return None

# Load custom doodle image
bg_b64 = get_base64_of_bin_file('bg.jpg')
if not bg_b64:
    bg_b64 = get_base64_of_bin_file('bg.png')

if bg_b64:
    bg_css = f"background-image: linear-gradient(rgba(239, 234, 226, 0.6), rgba(239, 234, 226, 0.6)), url('data:image/jpeg;base64,{bg_b64}'); background-size: 300px; background-repeat: repeat;"
else:
    bg_css = "background-color: #EFEAE2;"

st.markdown(f"""
<style>
    .stApp {{ background-color: #F4F4F9; }}

    /* Target the phone container */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.phone-marker) {{
        {bg_css}
        border-radius: 38px !important;
        border: 12px solid #222 !important;
        box-shadow: 0 20px 40px rgba(0,0,0,0.22) !important;
        max-width: 440px;
        margin: auto;
        padding: 0 !important;
        overflow: hidden;
    }}

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.phone-marker) > div {{
        padding: 0 16px 20px 16px !important;
    }}

    /* WhatsApp Top App Bar */
    .wa-header {{
        background-color: #075E54; color: white; padding: 14px 18px;
        margin: 0 -16px 14px -16px; display: flex; align-items: center;
        gap: 12px; font-family: 'Helvetica Neue', sans-serif;
        box-shadow: 0 2px 6px rgba(0,0,0,0.15);
    }}
    .wa-avatar {{
        width: 38px; height: 38px; border-radius: 50%;
        background-color: #25D366; display: flex; align-items: center;
        justify-content: center; font-weight: bold; font-size: 16px; color: #075E54;
    }}
    .wa-contact-name {{ font-weight: 600; font-size: 16px; }}
    .wa-contact-status {{ font-size: 12px; color: #D0E8E4; }}

    /* Hide Streamlit labels inside the phone */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.phone-marker) label {{
        display: none !important;
    }}

    div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea {{
        background-color: rgba(255, 255, 255, 0.95) !important;
        border-radius: 18px !important; border: 1px solid #DDD !important;
        font-family: 'Helvetica Neue', sans-serif; font-size: 14px !important;
        color: #111 !important;
    }}

    .wa-notice {{
        background-color: #FFF5C4; color: #54656F; font-size: 11.5px;
        text-align: center; padding: 6px 12px; border-radius: 8px;
        margin: 8px auto 14px auto; box-shadow: 0 1px 2px rgba(0,0,0,0.08);
        font-family: 'Helvetica Neue', sans-serif;
    }}

    /* WhatsApp Bubbles */
    .wa-bubble-in {{
        background-color: #FFFFFF; padding: 10px 14px 8px 14px;
        border-radius: 12px; border-top-left-radius: 0px;
        margin: 10px 25px 10px 0; box-shadow: 0 1px 2px rgba(0,0,0,0.13);
        font-family: 'Helvetica Neue', sans-serif; font-size: 14.5px;
        color: #111B21; line-height: 1.4;
    }}
    .wa-forwarded {{ font-size: 12px; font-style: italic; color: #667781; margin-bottom: 4px; }}
    .wa-sender {{ font-size: 12.5px; color: #D97706; font-weight: bold; margin-bottom: 4px; }}
    .wa-bubble-out {{
        background-color: #D9FDD3; padding: 9px 14px 7px 14px;
        border-radius: 12px; border-top-right-radius: 0px;
        margin: 12px 0 6px 45px; box-shadow: 0 1px 2px rgba(0,0,0,0.13);
        font-family: 'Helvetica Neue', sans-serif; font-size: 14px; color: #111B21;
    }}
    .wa-meta {{ font-size: 11px; color: #667781; text-align: right; margin-top: 4px; }}
    .wa-ticks {{ color: #53BDEB; font-weight: bold; }}

    /* Verdict Card */
    .verdict-card {{ padding: 20px; border-radius: 15px; margin-top: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); background: white; }}
    .verdict-scam    {{ border-left: 10px solid #FF4444; }}
    .verdict-genuine {{ border-left: 10px solid #00C851; }}
    .verdict-false   {{ border-left: 10px solid #FF8800; }}
    .verdict-cannot  {{ border-left: 10px solid #33B5E5; }}
    .big-verdict {{ font-size: 26px; font-weight: bold; margin: 0 0 8px 0; }}
</style>
""", unsafe_allow_html=True)

try:
    api_key = st.secrets["CAIMEX_API_KEY"]
    client = OpenAI(
        base_url="https://api.caimex.ai/v1",
        api_key=api_key,
        timeout=10.0,
        max_retries=0,
    )
except Exception:
    client = None

DATA = Path(__file__).parent / "data"

# ============================================================
# 2. TRUSTED FACTS + SYSTEM PROMPT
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
- Health: Cholera spreads through dirty water and food. NOT salt water or phone masts.
  No herbal cure for HIV. ARVs keep people healthy.
"""

SYSTEM_PROMPT = f"""You are Guardian, a family safety bot in Zimbabwe.
Classify the message into exactly one of: scam, false_information, genuine, cannot_check.
Give a 1-2 sentence reason and one safe next step. Never invent a source.
Use ONLY the facts below.

{TRUSTED_FACTS}

Decision rules:
- Asks for PIN, OTP, card number, or a code -> scam
- Asks for money to get something (prize, job, results) -> scam
- "Sent by mistake, send it back" -> scam
- Family emergency + send money + don't tell -> scam
- Health rumor (salt water, phone masts, HIV tea) -> false_information
- Chain message ("forward or pay", "line will close") -> false_information
- Official sender name + asks for nothing -> genuine
- Mentions money but asks in-person + receipt -> genuine
- Local hearsay, no source, no ask -> cannot_check

Reply EXACTLY:
Verdict: <one of the four>
Reason: <1-2 sentences>
Next Step: <one safe action>
"""

# ============================================================
# 3. RULE ENGINE
# ============================================================
def rule_engine(text, sender):
    t = text.lower()
    s = sender.lower().strip()

    official = s in ["mosi", "msasabank", "kopje-cc", "mobile money"]
    if official:
        if any(k in t for k in ["never ask", "we will never", "usapa", "haambokumbiri", "alert", "warning", "notice", "reminder", "security"]):
            return ("genuine", "Official sender name verified. It asks for nothing sensitive.", "Proceed as normal. This is a genuine notice or warning.")
        if "pin" in t and "never" not in t:
            return ("scam", "Official senders never ask for your PIN.", "Do not reply. Contact the official helpline.")
        if "$" not in t and "send" not in t:
            return ("genuine", "From an official sender name, and asks for nothing.", "No action needed.")

    if "mistake" in t and ("sent you" in t or "sent $" in t) and ("send it back" in t or "send back" in t or "ndokumbirawo" in t):
        return ("scam", "The 'sent by mistake' trick. Real money messages come from 'Mobile money', not a person.", "Check your own balance first. Do not send money back.")

    if any(k in t for k in ["police station", "in trouble", "friend's phone", "friends phone", "using a friend"]) and "send" in t and "$" in t:
        return ("scam", "Pretends to be family in trouble and asks for money fast. Classic emergency scam.", "Call the person on their usual number before sending anything.")
    if ("don't tell" in t or "dont tell" in t or "usaudze" in t) and "$" in t:
        return ("scam", "Asks you to keep it secret and send money — a strong scam signal.", "Call the person directly to verify.")

    if ("bank" in t or "msasa" in t) and ("pin" in t or "card number" in t or "blocked" in t):
        return ("scam", "Msasa Bank never asks for your PIN or card number by SMS.", "Do not reply. Call the number on the back of your bank card.")

    if any(k in t for k in ["free", "won", "prize", "lucky draw", "yahwina", "makorokoto", "mubairo", "congratulations"]) and any(k in t for k in ["link", "pin", "fee", "bhadhara", "www.", "http", "processing", "send $"]):
        return ("scam", "Prizes and free data never require a fee, link click, or PIN.", "Block the sender. Mosi offers are only via *555#.")

    if any(k in t for k in ["job", "mabasa", "interview", "vanodiwa", "vacancy"]) and any(k in t for k in ["fee", "$", "pay", "tumira"]):
        return ("scam", "Real employers and NGOs never charge a fee to apply.", "Do not pay. Report the number.")

    if "zimsec" in t and ("http" in t or "www." in t or ("pay" in t and "$" in t)):
        return ("scam", "ZIMSEC results come through schools, not paid WhatsApp links.", "Check with your child's school directly.")

    if "cholera" in t and any(k in t for k in ["salt", "masts", "towers", "mhepo", "air"]):
        return ("false_information", "Cholera spreads through dirty water and food, not salt water or phone masts.", "Boil or treat water and wash hands. Ignore this message.")
    if "hiv" in t and any(k in t for k in ["cure", "herbs", "tea", "moringa", "n'anga", "rapa"]):
        return ("false_information", "There is no herbal cure for HIV. ARVs are the only proven treatment.", "Do not stop ARVs. Visit a clinic.")

    if ("forward" in t or "tumira" in t) and any(k in t for k in ["people", "15", "20", "charge", "closed", "chat"]):
        return ("false_information", "Chain message hoax. Forwarding cannot change prices or close lines.", "Ignore and delete.")

    if any(k in t for k in ["in person", "pachena", "after church", "mushure mechechi"]) and any(k in t for k in ["receipt", "risiti"]):
        return ("genuine", "Mentions money, but asks you to pay in person and get a receipt. Nothing risky.", "Pay in person and keep the receipt.")

    if any(k in t for k in ["no need to reply", "i am fine", "i'm fine", "ndiri bho"]) and "$" not in t and "send" not in t:
        return ("genuine", "Looks like a family-emergency message, but it asks for nothing.", "No action needed.")

    if any(k in t for k in ["bus", "bhazi", "will leave", "richasimuka", "kwete 6am", "5am", "6am"]) and "$" not in t and "send" not in t:
        return ("genuine", "A normal family travel update. It asks for nothing.", "No action needed.")

    if any(k in t for k in ["school", "chikoro", "mopane", "meeting", "musangano", "parents", "vabereki"]) and "$" not in t and "send" not in t and "pay" not in t:
        return ("genuine", "A normal school notice. It asks for no money or details.", "No action needed.")

    if any(k in t for k in ["choir", "practice", "moved to", "hymn", "simba"]) and "$" not in t and "send" not in t:
        return ("genuine", "Shouting capitals, but just a normal group message. It asks for nothing.", "No action needed.")

    if "mosi" in t and any(k in t for k in ["1gb", "bonus", "bundle", "*555#", "dhaya"]) and "http" not in t and "www" not in t:
        return ("genuine", "From Mosi Mobile's real sender, with no link and no request; you can check with *555#.", "No action needed.")

    hearsay = ["accident", "power cut", "electricity", "fares", "closed", "water", "mvura", "magetsi", "bread", "price", "tsaona", "kombi", "chipatara", "i heard", "people are saying", "vanhu vari kuti", "rumour"]
    has_hearsay = any(k in t for k in hearsay)
    has_ask = any(k in t for k in ["$", "send", "pin", "fee", "pay", "bhadhara", "tumira"])
    if has_hearsay and not has_ask:
        return ("cannot_check", "Hearsay with no official source in the message.", "Verify with local authorities or wait for an official notice.")

    if "zimsec" in t and "whatsapp" in t:
        return ("false_information", "Not true: ZIMSEC results come through schools. It asks for nothing, so it is false information, not a scam.", "Check with your child's school.")

    if "mistake" in t and ("sent you" in t or "sent $" in t):
        return ("scam", "The 'sent by mistake' trick. Real money messages come from 'Mobile money', not a person.", "Check your own balance first. Do not send money back.")

    return (None, None, None)

def ask_ai(message, sender):
    resp = client.chat.completions.create(
        model="caimex/auto",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Sender: {sender}\nMessage: {message}"},
        ],
        temperature=0.1,
    )
    raw = resp.choices[0].message.content
    clean = raw.replace("*", "").replace("_", "")
    v = re.search(r"Verdict[:\s]+(\w+)", clean, re.IGNORECASE)
    r = re.search(r"Reason[:\s]+(.+)", clean, re.IGNORECASE)
    s = re.search(r"Next Step[:\s]+(.+)", clean, re.IGNORECASE)
    verdict = v.group(1).strip().lower() if v else "cannot_check"
    reason = r.group(1).strip() if r else "AI could not determine."
    step = s.group(1).strip() if s else "Verify manually."
    return verdict, reason, step

def analyse(message, sender, offline=False):
    verdict, reason, step = rule_engine(message, sender)
    if verdict is not None:
        return verdict, reason, step, "rules"
    if offline or client is None:
        return ("cannot_check", "Offline mode and the message didn't match a local rule.", "Verify manually with a trusted source.", "fallback")
    try:
        v, r, s = ask_ai(message, sender)
        return v, r, s, "ai"
    except Exception:
        return ("cannot_check", "AI unavailable and the message didn't match a local rule.", "Verify manually with a trusted source.", "fallback")

def guess_lang(text):
    shona = ["mari", "bhadhara", "tumira", "ndapota", "mabasa", "mvura", "magetsi", "amai", "baba", "gogo", "pachena", "risiti", "here", "nhasi", "kusvika", "vanhu", "kuti", "uye", "musangano", "chikoro"]
    hits = sum(1 for w in shona if w in text.lower())
    if hits >= 2:
        return "Shona"
    return "English / mixed"


# ============================================================
# 4. UI LAYOUT
# ============================================================
st.title("🛡️ Guardian: Family Scam Buster")
st.caption("Fast, offline-first WhatsApp message verification for families.")

with st.sidebar:
    st.header("⚙️ Demo Controls")
    force_offline = st.toggle("🔌 Simulate weak signal (offline mode)", value=False)
    if force_offline:
        st.caption("AI disabled. Only the local rule engine runs.")

    st.divider()
    st.header("⚡ Quick Demo Tests")
    
    if st.button("🚨 Scary BUT Genuine (SIM swap)", use_container_width=True):
        st.session_state.sender = "MOSI"
        st.session_state.message = "MOSI: Pane akumbira SIM swap yenhamba yako nhasi. Kana usiri iwe, enda kuchitoro cheMosi Mobile neID yako. Usapa munhu PIN yako."
        st.rerun()
    if st.button("🚨 Scary BUT Genuine (Bank warning)", use_container_width=True):
        st.session_state.sender = "MSASABANK"
        st.session_state.message = "MSASABANK: We will NEVER ask for your PIN or OTP. If anyone asks, do not share it."
        st.rerun()
    if st.button("💀 Fake Bank PIN Theft", use_container_width=True):
        st.session_state.sender = "+263 705 522 404"
        st.session_state.message = "Msasa Bank: Your account will be BLOCKED today. Reply with your card number and PIN, or call 0705 512 523 now."
        st.rerun()
    if st.button("⚠️ Health Misinformation", use_container_width=True):
        st.session_state.sender = "Forwarded many times"
        st.session_state.message = "Doctors confirm: drinking warm salt water every morning protects you from cholera. Forward to all your groups!"
        st.rerun()
    if st.button("❓ Local Hearsay", use_container_width=True):
        st.session_state.sender = "Neighbour"
        st.session_state.message = "People are saying kombi fares from Dzivarasekwa to town are going up to $2 from Monday."
        st.rerun()
    if st.button("✅ Genuine School Notice", use_container_width=True):
        st.session_state.sender = "Mopane High School (school SMS)"
        st.session_state.message = "Mopane High School: Musangano wevabereki neMugovera na9am muhoro yechikoro. Uyai nebhuku remishumo remwana. Hapana mari inodiwa."
        st.rerun()
    if st.button("✅ Genuine Burial Society", use_container_width=True):
        st.session_state.sender = "Community WhatsApp group"
        st.session_state.message = "Reminder: burial society money ($2) is due on Sunday. Please pay Busi Moyo IN PERSON after church, not by phone. Ask for a receipt."
        st.rerun()

    st.divider()
    st.header("🧪 Accuracy Test")
    if st.button("Run accuracy test", use_container_width=True):
        try:
            msgs = [json.loads(l) for l in open(DATA/"practice_messages.jsonl", encoding="utf-8") if l.strip()]
            key = {r["id"]: r for r in csv.DictReader(open(DATA/"practice_key.csv", encoding="utf-8"))}
            correct, misses = 0, []
            for m in msgs:
                v, _, _ = rule_engine(m["text"], m.get("from", ""))
                got = v if v else "AI"
                if got == key[m["id"]]["verdict"]:
                    correct += 1
                else:
                    misses.append(f"{m['id']}: got **{got}**, expected **{key[m['id']]['verdict']}**")
            pct = correct / len(msgs) * 100
            st.success(f"**{correct}/{len(msgs)} = {pct:.0f}%** (rules-only)")
            for line in misses:
                st.write(line)
        except Exception as e:
            st.error(f"Could not run test: {e}")

if "sender" not in st.session_state: st.session_state.sender = ""
if "message" not in st.session_state: st.session_state.message = ""

current_time = datetime.now().strftime("%H:%M")

col1, col2 = st.columns([1, 1.2], gap="large")

with col1:
    st.subheader("📱 Incoming WhatsApp")
    
    with st.container(border=True):
        # THIS MARKER IS CRUCIAL FOR THE CSS TARGET
        st.markdown('<div class="phone-marker"></div>', unsafe_allow_html=True)
        
        display_sender = st.session_state.sender if st.session_state.sender else "Unknown Contact"
        avatar_letter = display_sender[0].upper() if display_sender[0].isalpha() else "?"

        # Render header as a SINGLE LINE to prevent markdown code-block bugs
        st.markdown(f'<div class="wa-header"><div class="wa-avatar">{avatar_letter}</div><div class="wa-contact-info"><span class="wa-contact-name">{display_sender}</span><span class="wa-contact-status">online</span></div></div><div class="wa-notice">🔒 Messages are end-to-end encrypted.</div>', unsafe_allow_html=True)

        sender_input = st.text_input("Sender Name", value=st.session_state.sender, placeholder="Sender Name or Number")
        message_input = st.text_area("Message", value=st.session_state.message, height=100, placeholder="Paste suspicious message here...")

        # Render bubbles as a SINGLE LINE to prevent HTML text bug
        if message_input.strip():
            forwarded_html = '<div class="wa-forwarded">↪ Forwarded</div>' if "forward" in sender_input.lower() else ""
            safe_msg = message_input.replace('\n', '<br>') # Handle line breaks safely
            
            bubble_html = f'<div class="wa-bubble-in">{forwarded_html}<div class="wa-sender">{sender_input if sender_input else "Unknown Sender"}</div>{safe_msg}<div class="wa-meta">{current_time}</div></div><div class="wa-bubble-out">🛡️ Checking this with Guardian...<div class="wa-meta">{current_time} <span class="wa-ticks">✓✓</span></div></div>'
            st.markdown(bubble_html, unsafe_allow_html=True)

    st.write("")
    analyze_btn = st.button("🔍 Ask Guardian to Analyze", type="primary", use_container_width=True)

with col2:
    st.subheader("🛡️ Guardian's Verdict")
    if analyze_btn:
        if not message_input.strip():
            st.warning("Please paste a message first.")
        else:
            with st.spinner("Checking..."):
                verdict, reason, step, engine = analyse(message_input, sender_input, offline=force_offline)
                
            v = verdict.lower()
            if "scam" in v:
                css, icon = "verdict-scam", "🚨"
            elif "genuine" in v:
                css, icon = "verdict-genuine", "✅"
            elif "false" in v:
                css, icon = "verdict-false", "⚠️"
            else:
                css, icon = "verdict-cannot", "❓"

            st.markdown(f'<div class="verdict-card {css}"><p class="big-verdict">{icon} {verdict.replace("_", " ").upper()}</p><p style="font-size:16px;"><b>Reason:</b> {reason}</p><p style="font-size:16px;"><b>Safe next step:</b> {step}</p></div>', unsafe_allow_html=True)

            st.caption(f"🌐 Detected language: **{guess_lang(message_input)}**")

            with st.expander("🔍 Show your work (debug trace)"):
                if engine == "rules":
                    st.success("Engine: **Local Rule Engine** (offline, instant)")
                    st.write(f"- Sender checked: `{sender_input or '(none)'}`")
                    st.write("- Matched against trusted facts and known scam patterns.")
                elif engine == "ai":
                    st.info("Engine: **CAIMEx AI** + trusted-facts context")
                    st.write("- Rule engine found no confident match.")
                    st.write("- AI classified using only the trusted-facts list.")
                else:
                    st.warning("Engine: **Offline fallback**")
                    st.write("- AI unavailable and no local rule matched.")
                    st.write("- Safest answer shown: `cannot_check`.")
