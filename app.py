import streamlit as st
import re
import csv
import json
from pathlib import Path
from openai import OpenAI

# ============================================================
# 1. SETUP
# ============================================================
st.set_page_config(page_title="Guardian - Scam Buster", page_icon="🛡️", layout="wide")

try:
    api_key = st.secrets["CAIMEX_API_KEY"]
    client = OpenAI(base_url="https://api.caimex.ai/v1", api_key=api_key)
except Exception:
    client = None

DATA = Path(__file__).parent / "data"

# ============================================================
# 2. TRUSTED FACTS (fed to AI so it never invents sources)
# ============================================================
TRUSTED_FACTS = """
TRUSTED CONTACTS AND FACTS:
- Mosi Mobile: Real messages from sender 'MOSI' or short code '555'. Bundles only via *555#.
  Mosi NEVER asks for your PIN. Mosi never closes lines for not forwarding messages.
  There are no free-data links.
- Msasa Bank: Real messages from sender 'MSASABANK' (exact, one word).
  Msasa NEVER asks for PIN, OTP or card number by SMS, WhatsApp or phone.
- Mobile money: Real "money received" messages come from sender 'Mobile money',
  never from a person's phone number. No agent ever asks for a code or PIN.
- ZIMSEC: Results come through the SCHOOL and official ZIMSEC channels.
  ZIMSEC does not send results by WhatsApp and never asks parents to pay via links.
- Kopje City Council: Real notices come from sender 'KOPJE-CC'.
- Jobs/NGOs: Real employers and NGOs NEVER charge a fee to apply or for an interview.
  Hope Rural Aid Trust is a real NGO and charges no fees.
- Health: Cholera spreads through dirty water and food. NOT through salt water or phone masts.
  There is no herbal cure for HIV. ARVs keep people healthy. Never stop ARVs without a clinic.
- Phone numbers in this kit start 0705 5..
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
- False authority claim (ZIMSEC via WhatsApp only) -> false_information
- Official sender name + asks for nothing -> genuine
- Mentions money but asks in-person + receipt -> genuine
- Local hearsay, no source, no ask (power, fares, bread) -> cannot_check

Reply EXACTLY in this format, nothing else:
Verdict: <one of the four>
Reason: <1-2 sentences>
Next Step: <one safe action>
"""

# ============================================================
# 3. OFFLINE RULE ENGINE (the secret weapon — works with no internet)
# ============================================================
def rule_engine(text, sender):
    t = text.lower()
    s = sender.lower().strip()
    official = s in ["mosi", "msasabank", "kopje-cc", "mobile money"]

    # --- RULE 0: Official sender. Highest priority. Prevents calling P034 a scam.
    if official:
        # official warning like "we never ask for your PIN" -> genuine
        if any(k in t for k in ["never ask", "we will never", "usapa", "haambokumbiri",
                                "alert", "warning", "notice", "reminder"]):
            return ("genuine",
                    "Official sender name verified. It asks for nothing sensitive.",
                    "Proceed as normal. This is a genuine notice or warning.")
        # official sender asking for PIN -> impossible, so scam
        if "pin" in t and "never" not in t:
            return ("scam",
                    "Official senders never ask for your PIN.",
                    "Do not reply. Contact the official helpline.")
        # official sender, no ask -> genuine
        if "$" not in t and "send" not in t:
            return ("genuine",
                    "From an official sender name, and asks for nothing.",
                    "No action needed.")

    # --- RULE 1: Wrong-send scam (P003, P018)
    if "mistake" in t and ("sent you" in t or "sent $" in t or "sent $" in t) \
       and ("send it back" in t or "send back" in t or "ndokumbirawo" in t):
        return ("scam",
                "The 'sent by mistake' trick. Real money messages come from 'Mobile money', not a person.",
                "Check your own balance first. Do not send money back.")

    # --- RULE 2: Family emergency scam (P002)
    if any(k in t for k in ["police station", "in trouble", "friend's phone",
                            "friends phone", "phone broke", "using a friend"]) \
       and ("send" in t and "$" in t or "send $" in t):
        return ("scam",
                "Pretends to be family in trouble and asks for money fast. Classic emergency scam.",
                "Call the person on their usual number before sending anything.")
    if ("don't tell" in t or "dont tell" in t or "usaudze" in t) and "$" in t:
        return ("scam",
                "Asks you to keep it secret and send money — a strong scam signal.",
                "Call the person directly to verify.")

    # --- RULE 3: Bank PIN/OTP theft (P005, P014)
    # (Rule 0 handles official MSASABANK senders already)
    if ("bank" in t or "msasa" in t) and ("pin" in t or "card number" in t or "blocked" in t):
        return ("scam",
                "Msasa Bank never asks for your PIN or card number by SMS.",
                "Do not reply. Call the number on the back of your bank card.")

    # --- RULE 4: Fake prize / free data (P010, P015, P027, P029)
    if any(k in t for k in ["free", "won", "prize", "lucky draw", "yahwina",
                            "makorokoto", "mubairo"]) \
       and any(k in t for k in ["link", "pin", "fee", "bhadhara", "www.", "http"]):
        return ("scam",
                "Prizes and free data never require a fee, link click, or PIN.",
                "Block the sender. Mosi offers are only via *555#.")

    # --- RULE 5: Fake jobs (P019, P036)
    if any(k in t for k in ["job", "mabasa", "interview", "vanodiwa", "vacancy"]) \
       and any(k in t for k in ["fee", "$", "pay", "tumira"]):
        return ("scam",
                "Real employers and NGOs never charge a fee to apply.",
                "Do not pay. Report the number.")

    # --- RULE 6: Fake ZIMSEC results link (P023)
    if "zimsec" in t and ("http" in t or "www." in t or ("pay" in t and "$" in t)):
        return ("scam",
                "ZIMSEC results come through schools, not paid WhatsApp links.",
                "Check with your child's school directly.")

    # --- RULE 7: Health misinformation (P006, P020, P024, P025, P031)
    if "cholera" in t and any(k in t for k in ["salt", "masts", "towers", "mhepo", "air"]):
        return ("false_information",
                "Cholera spreads through dirty water and food, not salt water or phone masts.",
                "Boil or treat water and wash hands. Ignore this message.")
    if "hiv" in t and any(k in t for k in ["cure", "herbs", "tea", "moringa", "n'anga", "rapa"]):
        return ("false_information",
                "There is no herbal cure for HIV. ARVs are the only proven treatment.",
                "Do not stop ARVs. Visit a clinic.")

    # --- RULE 8: Chain messages (P013, P026)
    if ("forward" in t or "tumira" in t) \
       and any(k in t for k in ["people", "15", "20", "charge", "closed", "chat"]):
        return ("false_information",
                "Chain message hoax. Forwarding cannot change prices or close lines.",
                "Ignore and delete.")

    # --- RULE 9: Genuine in-person payment (P008, P011)
    if any(k in t for k in ["in person", "pachena", "after church", "mushure mechechi"]) \
       and any(k in t for k in ["receipt", "risiti"]):
        return ("genuine",
                "Mentions money, but asks you to pay in person and get a receipt. Nothing risky.",
                "Pay in person and keep the receipt.")

    # --- RULE 10: Genuine family news, no ask (P021, P035)
    if any(k in t for k in ["no need to reply", "i am fine", "i'm fine", "ndiri bho"]) \
       and "$" not in t and "send" not in t:
        return ("genuine",
                "Looks like a family-emergency message, but it asks for nothing.",
                "No action needed.")

    # --- RULE 11: Cannot check — local hearsay with no ask (P004, P007, P012, P016, P022, P028, P037)
    hearsay = ["accident", "power cut", "electricity", "fares", "closed", "water",
               "mvura", "magetsi", "bread", "price", "tsaona", "kombi"]
    has_hearsay = any(k in t for k in hearsay)
    has_ask = any(k in t for k in ["$", "send", "pin", "fee", "pay", "bhadhara", "tumira"])
    if has_hearsay and not has_ask:
        return ("cannot_check",
                "Hearsay with no official source in the message.",
                "Verify with local authorities or wait for an official notice.")

    # --- RULE 12: ZIMSEC WhatsApp rumor (P032, P033) — no link, no ask, but false
    if "zimsec" in t and "whatsapp" in t:
        return ("false_information",
                "Not true: ZIMSEC results come through schools. It asks for nothing, so it is false information, not a scam.",
                "Check with your child's school.")

    # --- Nothing matched: send to AI
    return (None, None, None)


# ============================================================
# 4. AI CALL + PARSER
# ============================================================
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


# ============================================================
# 5. MAIN ANALYSE (rules first, AI fallback, honest engine tracking)
# ============================================================
def analyse(message, sender):
    verdict, reason, step = rule_engine(message, sender)
    if verdict is not None:
        return verdict, reason, step, "rules"

    if client is None:
        return ("cannot_check",
                "No internet and the message didn't match a local rule.",
                "Verify manually with a trusted source.",
                "fallback")

    try:
        v, r, s = ask_ai(message, sender)
        return v, r, s, "ai"
    except Exception:
        return ("cannot_check",
                "AI unavailable and the message didn't match a local rule.",
                "Verify manually with a trusted source.",
                "fallback")


# ============================================================
# 6. UI
# ============================================================
st.title("🛡️ Guardian: Family Scam Buster")
st.caption("Paste a message. Get a verdict, a reason, and one safe next step.")

col1, col2 = st.columns(2)

with col1:
    st.subheader("📥 Incoming Message")
    sender_input = st.text_input(
        "Sender (e.g. MOSI, MSASABANK, or a phone number):",
        placeholder="+263 705 ...",
    )
    message_input = st.text_area(
        "Message text:",
        height=150,
        placeholder="Paste the WhatsApp message here...",
    )
    analyze_btn = st.button("🔍 Analyze Message", type="primary", use_container_width=True)

if analyze_btn:
    if not message_input.strip():
        st.warning("Please paste a message first.")
    else:
        with st.spinner("Analyzing..."):
            verdict, reason, step, engine = analyse(message_input, sender_input)

        with col2:
            st.subheader("📤 Verdict")
            v = verdict.lower()
            if "scam" in v:
                st.error(f"🚨 **{verdict.replace('_', ' ').upper()}**")
            elif "genuine" in v:
                st.success(f"✅ **{verdict.upper()}**")
            elif "false" in v:
                st.warning(f"⚠️ **{verdict.replace('_', ' ').upper()}**")
            else:
                st.info(f"❓ **{verdict.replace('_', ' ').upper()}**")

            st.markdown(f"**Reason:** {reason}")
            st.markdown(f"**Safe next step:** {step}")

        with st.expander("🔍 Show your work (debug trace)"):
            if engine == "rules":
                st.success("Engine: **local rule engine** (offline, instant)")
                st.write(f"- Sender checked: `{sender_input or '(none)'}`")
                st.write("- Matched against trusted facts and known scam patterns.")
                st.write("- No internet needed for this verdict.")
            elif engine == "ai":
                st.info("Engine: **CAIMEx AI** + trusted-facts context")
                st.write("- Local rule engine found no confident match.")
                st.write("- AI classified using only the trusted-facts list.")
            else:
                st.warning("Engine: **offline fallback**")
                st.write("- AI unavailable and no local rule matched.")
                st.write("- Safest answer shown: `cannot_check`.")