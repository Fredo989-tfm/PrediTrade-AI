"""Assistant IA (Gemini)."""
import streamlit as st

from preditrade.reglages import reglage_bool


@st.cache_resource
def gemini_client():
    try:
        from google import genai
        return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    except: return None

def assistant_gemini(q,c):
    if not (st.session_state.is_premium or reglage_bool("gratuit_assistant_ia")): return "⚠️ Premium."
    cl=gemini_client()
    if cl is None: return "⚠️ Gemini non configuré."
    r=cl.models.generate_content(model="gemini-2.0-flash",contents=f"Tu es PrediTrade AI, expert trading. Français 5 phrases max.\nQuestion:{q}\nContexte:{c}"); return r.text
