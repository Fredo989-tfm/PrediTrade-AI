"""Page « Historique »."""
import streamlit as st
import pandas as pd


def afficher():
    st.title("Historique")
    if st.session_state.history: st.dataframe(pd.DataFrame(st.session_state.history),use_container_width=True)
    else: st.info("Aucune analyse")
