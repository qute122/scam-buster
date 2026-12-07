import streamlit as st
import re
import base64
from pathlib import Path
from openai import OpenAI

# ============================================================
# 1. SETUP & STYLING (The Phone Mockup with Custom Background)
# ============================================================
st.set_page_config(page_title="Guardian - Scam Buster", page_icon="🛡️", layout="wide")

# Function to load the local image as base64 for CSS
def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()

# Try to load the background image if it exists
try:
    bg_img = get_base64_of_bin_file('bg.jpg')
    bg_css = f"background-image: url('data:image/png;base64,{bg_img}'); background-size: cover; background-position: center;"
except FileNotFoundError:
    bg_css = "background-color: #EFEAE2;" # Fallback if image is missing

st.markdown(f"""
<style>
    /* Main app background */
    .stApp {{ background-color: #F4F4F9; }}
    
    /* Phone Mockup Container */
    .phone-container {{
        {bg_css}
        border-radius: 40px;
        padding: 25px;
        box-shadow: 0 15px 35px rgba(0,0,0,0.2);
        border: 12px solid #333;
        max-width: 450px;
        margin: auto;
        position: relative;
        min-height: 600px;
    }}
    
    /* Hide the ugly Streamlit labels */
    div[data-testid="stTextInput"] label, div[data-testid="stTextArea"] label {{
        display: none !important;
    }}
    
    /* Style the input fields to look like phone text fields */
    div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea {{
        background-color: rgba(255, 255, 255, 0.9) !important;
        border-radius: 15px !important;
        border: 1px solid #CCC !important;
        font-family: 'Helvetica Neue', sans-serif;
        font-size: 14px !important;
        color: #333 !important;
    }}
    
    /* WhatsApp Bubbles */
    .wa-bubble {{
        background-color: white;
        padding: 12px 15px;
        border-radius: 15px;
        border-top-left-radius: 0; /* WhatsApp style corner */
        margin-top: 20px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        font-family: 'Helvetica Neue', sans-serif;
        font-size: 15px;
        color: #333;
        position: relative;
    }}
    .wa-sender {{
        font-size: 12px;
        color: #128C7E; /* WhatsApp green */
        font-weight: bold;
        margin-bottom: 5px;
    }}
    
    /* Verdict Card Styling */
    .verdict-card {{
        padding: 25px;
        border-radius: 20px;
        margin-top: 20px;
        box-shadow: 0 8px 15px rgba(0,0,0,0.1);
    }}
    .verdict-scam {{ background-color: #FFE5E5; border-left: 12px solid #FF4444; color: #8B0000; }}
    .verdict-genuine {{ background-color: #E5FFE5; border-left: 12px solid #00C851; color: #006400; }}
    .verdict-false {{ background-color: #FFF4E5; border-left: 12px solid #FF8800; color: #8B4500; }}
    .verdict-cannot {{ background-color: #E5F2FF; border-left: 12px solid #33B5E5; color: #005580; }}
</style>
""", unsafe_allow_html=True)


# ============================================================
# 2. TRUSTED FACTS & PROMPT
# ============================================================
# [PASTE YOUR TRUSTED_FACTS AND SYSTEM_PROMPT HERE]

# ============================================================
# 3. FUNCTIONS (Rule Engine, AI Call, Analyse)
# ============================================================
# [PASTE YOUR rule_engine, ask_ai, AND analyse FUNCTIONS HERE]


# ============================================================
# 4. UI LAYOUT
# ============================================================
st.title("🛡️ Guardian: Family Scam Buster")
st.caption("Fast, offline-first WhatsApp message verification for families.")

# --- SIDEBAR: QUICK TESTING BUTTONS ---
with st.sidebar:
    st.header("⚡ Quick Demo Tests")
    st.write("Click a message to instantly test the bot:")
    
    if st.button("🚨 Scary BUT Genuine (Mosi SIM Swap)", use_container_width=True):
        st.session_state.sender = "MOSI"
        st.session_state.message = "MOSI: Pane akumbira SIM swap yenhamba yako nhasi. Kana usiri iwe, enda kuchitoro cheMosi Mobile neID yako. Usapa munhu PIN yako."
        st.rerun()
        
    if st.button("🚨 Scary BUT Genuine (Bank Warning)", use_container_width=True):
        st.session_state.sender = "MSASABANK"
        st.session_state.message = "MSASABANK: We will NEVER ask for your PIN or OTP. If anyone asks, do not share it. Call the number on the back of your card if unsure."
        st.rerun()

    if st.button("💀 Fake Bank PIN Theft", use_container_width=True):
        st.session_state.sender = "+263 705 522 404"
        st.session_state.message = "Msasa Bank: Your account will be BLOCKED today because of a system update. Reply with your card number and PIN, or call 0705 512 523 now to keep it open."
        st.rerun()

    if st.button("⚠️ Health Misinformation", use_container_width=True):
        st.session_state.sender = "Forwarded many times"
        st.session_state.message = "Doctors confirm: drinking warm salt water every morning protects you from cholera. Forward to all your groups!"
        st.rerun()

# Initialize session state variables
if "sender" not in st.session_state: st.session_state.sender = ""
if "message" not in st.session_state: st.session_state.message = ""

# --- MAIN UI ---
col1, col2 = st.columns([1, 1.2], gap="large")

with col1:
    st.subheader("📱 Incoming WhatsApp")
    
    # Phone Interface Mockup
    st.markdown('<div class="phone-container">', unsafe_allow_html=True)
    
    # Inputs (Labels are hidden by CSS)
    sender_input = st.text_input("Sender Name", value=st.session_state.sender, placeholder="Sender Name (e.g., MOSI)")
    message_input = st.text_area("Message", value=st.session_state.message, height=120, placeholder="Paste message here...")
    
    # Display the message bubble inside the phone over the cute background
    if message_input:
        st.markdown(f"""
        <div class="wa-bubble">
            <div class="wa-sender">{sender_input if sender_input else "Unknown Sender"}</div>
            {message_input}
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Analyze Button
    analyze_btn = st.button("🔍 Ask Guardian to Analyze", type="primary", use_container_width=True)


with col2:
    st.subheader("🛡️ Guardian's Verdict")
    
    if analyze_btn:
        if not message_input.strip():
            st.warning("Please paste a message first.")
        else:
            with st.spinner("Analyzing..."):
                # [CALL YOUR ANALYSE FUNCTION HERE]
                # Example: verdict, reason, step, engine = analyse(message_input, sender_input)
                pass 
                
                # --- TEMPORARY DUMMY DATA FOR UI TESTING ---
                verdict, reason, step, engine = "scam", "This is a test reason.", "This is a test step.", "rules"
                # --------------------------------------------

                v = verdict.lower()
                if "scam" in v:
                    css_class = "verdict-scam"
                    icon = "🚨"
                elif "genuine" in v:
                    css_class = "verdict-genuine"
                    icon = "✅"
                elif "false" in v:
                    css_class = "verdict-false"
                    icon = "⚠️"
                else:
                    css_class = "verdict-cannot"
                    icon = "❓"

                # Render the beautiful verdict card
                st.markdown(f"""
                <div class="verdict-card {css_class}">
                    <h2 style="margin-top:0; font-family: Arial, sans-serif;">{icon} {verdict.replace('_', ' ').upper()}</h2>
                    <p style="font-size: 18px;"><b>Reason:</b> {reason}</p>
                    <p style="font-size: 18px;"><b>Safe Next Step:</b> {step}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Show Your Work Toggle
                with st.expander("🔍 Show your work (Debug Trace)"):
                    if engine == "rules":
                        st.success("Engine: **Local Rule Engine** (Offline, Instant)")
                        st.write(f"- Sender verified: `{sender_input}`")
                        st.write("- Matched against trusted facts and known scam patterns.")
                    elif engine == "ai":
                        st.info("Engine: **CAIMEx AI**")
                        st.write("- Rule engine had no match. AI classified using trusted facts.")
                    else:
                        st.warning("Engine: **Offline Fallback**")
