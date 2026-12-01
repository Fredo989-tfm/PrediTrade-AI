"""Page « Assistant IA »."""
import streamlit as st

from preditrade.assistant import assistant_gemini
from preditrade.reglages import reglage_bool


def afficher():
    st.title("Assistant IA")
    if not (st.session_state.is_premium or reglage_bool("gratuit_assistant_ia")): st.warning("Premium requis")
    else:
        q=st.text_area("Question")
        if st.button("Envoyer"):
            ctx=str(st.session_state.history[-3:])
            with st.spinner("IA..."): rep=assistant_gemini(q,ctx); st.markdown(rep)
