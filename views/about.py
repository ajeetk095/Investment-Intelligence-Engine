import time
from pathlib import Path

import streamlit as st

from services import contact
from ui import layout as L

L.page_header("about", "Quantitative finance & AI professional: building tools that bridge code and capital.")
PHOTO_FILE = Path(__file__).resolve().parents[1] / "assets" / "profile.jpg"  # optional local photo

i1, i2 = st.columns([1, 3], gap="large")
with i1:
    if PHOTO_FILE.exists():
        st.image(str(PHOTO_FILE), width=160)
    else:
        st.markdown('<div class="af-avatar" role="img" aria-label="Ajeet Kumar">AK</div>', unsafe_allow_html=True)
with i2:
    st.markdown("""
**Ajeet Kumar, Quantitative Finance & AI Professional**

*"Bridging code & capital."* Quantitative finance specialist with an M.Sc. in Financial Engineering
and a B.Tech in IT. Turns complex data into alpha using Python, C++, SQL and ML, from Markowitz MVO
and Black-Litterman to Monte Carlo and deep learning.

**Highlights:** 1st Place, IIT Kanpur ML Hackathon · Felicitated by the President of India ·
AI systems built at Algo8.ai and Amul. Seeking full-time Quant Research / Financial Engineering roles.
""")
c1, c2, c3 = st.columns(3)
c1.link_button("🔗 LinkedIn", "https://www.linkedin.com/in/ajeek095/", use_container_width=True)
c2.link_button("🐙 GitHub", "https://github.com/ajeetk095", use_container_width=True)
c3.link_button("✉️ Hire me", f"mailto:{contact.RECIPIENT}?subject=Quant%20role%20inquiry", use_container_width=True)

st.divider()
st.header("Send me a message")
with st.form("developer_contact_form", clear_on_submit=False):
    name = st.text_input("Your name", placeholder="Jane Doe", max_chars=contact.LIMITS["name"])
    visitor_email = st.text_input("Your email", placeholder="you@example.com", max_chars=contact.LIMITS["email"])
    subject = st.text_input("Subject", max_chars=contact.LIMITS["subject"])
    message = st.text_area("Message", height=160, max_chars=contact.LIMITS["message"])
    send = st.form_submit_button("Send mail", type="primary")

if send:
    name, visitor_email, subject, message = (v.strip() for v in (name, visitor_email, subject, message))
    wait = contact.cooldown_remaining(st.session_state.get("last_contact_sent"))
    errors = contact.validate(name, visitor_email, subject, message)
    if wait:
        st.warning(f"Please wait {wait} seconds before sending another message.")
    elif errors:
        for e in errors:
            st.error(e)
    else:
        sent = False
        try:
            with st.spinner("Sending…"):
                contact.send_email(st.secrets, name, visitor_email, subject, message)
            st.session_state["last_contact_sent"] = time.time()
            st.success("Message sent. Thank you, I'll get back to you soon.")
            sent = True
        except contact.MissingCredentials:
            st.warning("Direct sending isn't configured on this deployment.")
        except Exception:  # never echo server details to visitors
            st.warning("The message could not be sent right now.")
        if not sent:
            st.info("You can send it from your mail app instead.")
            st.link_button("📨 Open in mail app", contact.mailto_link(name, visitor_email, subject, message))
